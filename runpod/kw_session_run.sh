#!/bin/bash
# Drive a KW session pod (runpod/kw_session_pod.sh) from the sandbox.
#   bash runpod/kw_session_run.sh dry                       free sandbox dry run of the exact pod script (always first)
#   bash runpod/kw_session_run.sh start                     rent ONE Secure GPU pod (cap = min(CAP, balance-KEEP)), upload cast pack
#   bash runpod/kw_session_run.sh cmd "stills ep_x:1,2;ep_y:3"   |  cmd "full ep_x Out.mp4"
#   bash runpod/kw_session_run.sh wait "STILLS DONE|FULL DONE"   poll status until the pattern (or pod gone)
#   bash runpod/kw_session_run.sh get <name>                download out/<name> to /tmp/kws/
#   bash runpod/kw_session_run.sh end                       terminate + delete the pod (ALWAYS after downloads)
# Needs: /tmp/kwa_cast.tgz (git archive of kw-assets tag humgen/cast humgen/tex), /tmp/rp_tok, RunPod credential handle.
set -u; OSR=$(cd "$(dirname "$0")/.." && pwd); BR=${BRANCH:-runpod-gpu}; CAP=${CAP:-3.00}; KEEP=${KEEP:-2.00}
H=${RP_HANDLE:-custom-cred:82b568b8-93c9-412c-aa78-55b3b9ffc446@api.runpod.io}; API=https://api.runpod.io/v2
rp(){ pplx credentials run $H -- curl -s "$@"; }
D=/tmp/kws; mkdir -p $D; L=$D/run.log; log(){ echo "$(date -u +%H:%M:%S) $*" | tee -a $L; }
PACK=${PACK:-/tmp/kwa_cast.tgz}; [ -f $D/session.env ] && . $D/session.env
case "${1:-}" in
dry)
  DW=$D/dryws; rm -rf $DW; mkdir -p $DW; DT=dry$RANDOM$RANDOM; DP=8766; DU="http://127.0.0.1:$DP"
  env DRYRUN=1 W=$DW KW_PORT=$DP DROP_TOKEN=$DT DRY_REPO=$OSR DRY_BL=/tmp/blender-4.2.3-linux-x64/blender BRANCH=$BR \
      PAR=1 TH=2 PCT_STILLS=15 SAMPLES=4 PCT_FULL=10 FSAMPLES=2 DRY_N=2 MAXMIN=60 IDLEMIN=30 \
      bash $OSR/runpod/kw_session_pod.sh > $D/dry_pod.log 2>&1 & PID=$!
  for i in $(seq 1 60); do curl -s -m 5 "$DU/status?t=$DT" | grep -q "drop server" && break; sleep 1; done
  c=$(curl -s -m 600 -T $PACK "$DU/up?t=$DT&n=kwa.tgz" -w '%{http_code}' -o /dev/null); log "dry upload $c"
  echo "stills ${DRY_SPEC:-ep_clamp:408}" > $D/c.txt; curl -s -T $D/c.txt "$DU/up?t=$DT&n=cmd.txt" >/dev/null
  for i in $(seq 1 400); do curl -s -m 5 "$DU/status?t=$DT" | grep -q "STILLS DONE" && break; sleep 5; done
  c2=$(curl -s -m 300 -o $D/dry_stills.tgz "$DU/out?t=$DT&n=stills_1.tgz" -w '%{http_code}')
  echo "full ep_clamp dry.mp4" > $D/c.txt; curl -s -T $D/c.txt "$DU/up?t=$DT&n=cmd.txt" >/dev/null
  for i in $(seq 1 400); do curl -s -m 5 "$DU/status?t=$DT" | grep -q "FULL DONE" && break; sleep 5; done
  curl -s "$DU/status?t=$DT" > $D/dry_status.txt; touch $DW/drop/dryend; wait $PID; kill $(cat $DW/recv.pid) 2>/dev/null
  ok=1; [ "$c" = 200 ] && [ "$c2" = 200 ] || ok=0; tar tzf $D/dry_stills.tgz 2>/dev/null | grep -q "stills/ep_clamp/f0408.png" || ok=0
  grep -q "FULL DONE dry.mp4" $D/dry_status.txt || ok=0; grep -q "render done 2/2" $D/dry_status.txt || ok=0
  grep -q "DRYRUN timer armed" $D/dry_status.txt || ok=0
  tar xzf $D/dry_stills.tgz -C $D stills 2>/dev/null; rm -f $D/dry_stills.tgz
  cat $D/dry_status.txt; [ $ok = 1 ] && { rm -rf $DW; log "DRY RUN PASS (stills + full + timer + drop server)"; } || { rm -rf $DW/kwa; log "DRY RUN FAILED (logs kept in $DW)"; exit 3; } ;;
start)
  grep -q "DRY RUN PASS" $L 2>/dev/null || { log "run dry first"; exit 3; }
  BAL=$(rp $API/billing/balance | python3 -c "import json,sys;print(json.load(sys.stdin).get('balanceAmount',0))")
  LIMUSD=$(python3 -c "print(round(min($CAP, $BAL - $KEEP), 2))"); log "balance \$$BAL -> cap \$$LIMUSD"
  python3 -c "import sys;sys.exit(0 if $LIMUSD > 0.5 else 1)" || { log "NOT ENOUGH BALANCE"; exit 4; }
  mkreq(){ python3 - "$1" $2 "$(cat /tmp/rp_tok)" $3 "$BR" <<'P'
import json,os,sys
g,v,t,mm,br=sys.argv[1],int(sys.argv[2]),*sys.argv[3:]
print(json.dumps({"name":"kw-session","cloud":"SECURE","gpu":{"id":g,"count":1,"minVcpuCountPerGpu":v},
 "image":"runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04","disk":60,"ports":["8000/http"],
 "env":{"DROP_TOKEN":t,"BRANCH":br,"PAR":"8","TH":"4","MAXMIN":mm,"IDLEMIN":"25","SAMPLES":"64","PCT_STILLS":"60","FSAMPLES":"128","KW_HG_MOTION":os.environ.get("KW_HG_MOTION","0"),"NVIDIA_DRIVER_CAPABILITIES":"all"},
 "cmd":["bash","-c",f"curl -fsSL https://raw.githubusercontent.com/spsangha/oddloop-studio/{br}/runpod/kw_session_pod.sh -o /b.sh && bash /b.sh > /workspace_boot.log 2>&1"]}))
P
  }
  GPUS=("NVIDIA RTX 6000 Ada Generation" "NVIDIA L40S" "NVIDIA GeForce RTX 4090" "NVIDIA H100 80GB HBM3" "NVIDIA H100 PCIe")
  price(){ case "$1" in *H100*) echo 4.4;; *4090*) echo 0.7;; *) echo 1.0;; esac; }
  ID=""; for v in 32 24 16; do for g in "${GPUS[@]}"; do
    MM=$(python3 -c "print(int($LIMUSD/$(price "$g")*60))"); mkreq "$g" $v $MM > $D/pod.json
    R=$(rp -X POST $API/pods -H 'content-type: application/json' -d @$D/pod.json); ID=$(echo "$R" | python3 -c "import json,sys;print(json.load(sys.stdin).get('id') or '')" 2>/dev/null)
    [ -n "$ID" ] && { log "pod $ID $g vcpu>=$v guard ${MM}min"; break 2; }
  done; done
  [ -z "$ID" ] && { log "NO MACHINE AVAILABLE"; exit 5; }
  U="https://$ID-8000.proxy.runpod.net"; CPH=$(rp $API/pods/$ID | python3 -c "import json,sys;print(json.load(sys.stdin).get('cost') or 1.0)" 2>/dev/null)
  printf 'ID=%s\nU=%s\nTS=%s\nCPH=%s\n' $ID $U $(date +%s) $CPH > $D/session.env; log "cost/h \$$CPH"
  T=$(cat /tmp/rp_tok); for i in $(seq 1 200); do curl -s -m 10 "$U/status?t=$T" | grep -q "drop server" && break; sleep 3; done
  for i in 1 2 3; do c=$(curl -s -m 1200 -T $PACK "$U/up?t=$T&n=kwa.tgz" -w '%{http_code}' -o /dev/null); log "upload $c"; [ "$c" = 200 ] && break; sleep 5; done ;;
cmd) T=$(cat /tmp/rp_tok); echo "$2" > $D/c.txt; c=$(curl -s -m 60 -T $D/c.txt "$U/up?t=$T&n=cmd.txt" -w '%{http_code}' -o /dev/null); log "cmd '$2' -> $c" ;;
wait) T=$(cat /tmp/rp_tok); for i in $(seq 1 ${3:-400}); do s=$(curl -s -m 10 "$U/status?t=$T"); echo "$s" | grep -qE "$2|NO GPU|self-remove" && break; sleep 15; done; echo "$s" | tail -4 ;;
status) T=$(cat /tmp/rp_tok); curl -s -m 10 "$U/status?t=$T" | tail -${2:-6} ;;
get) T=$(cat /tmp/rp_tok); c=$(curl -s -m 1200 -o $D/$2 "$U/out?t=$T&n=$2" -w '%{http_code}'); log "get $2 $c $(du -h $D/$2 | cut -f1)" ;;
end) rp -X POST $API/pods/$ID/action -H 'content-type: application/json' -d '{"action":"terminate"}' >/dev/null 2>&1; rp -X DELETE $API/pods/$ID >/dev/null 2>&1; sleep 5
  log "terminated $ID after $(( $(date +%s) - TS ))s at \$$CPH/h; pods: $(rp $API/pods | head -c 120); balance $(rp $API/billing/balance)"; rm -f $D/session.env ;;
*) sed -n 2,10p $0 ;;
esac
