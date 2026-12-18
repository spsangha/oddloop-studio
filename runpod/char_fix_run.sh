#!/bin/bash
# Daily character fix, one command:  SLUG=named_Ben FIX=runpod/char_fix_brows.py NAME=Ben bash runpod/char_fix_run.sh
# 1 free DRYRUN of char_fix_pod.sh (owner rule)  2 balance; cap = min(CAP 0.30, balance - 0.05) (owner 18 Dec: may spend to 0)
# 3 ONE pod, cheapest first (RTX 4090 community -> L40S -> others)  4 upload 5-min HG pack links  5 poll, download, terminate,
# confirm no pods. DRY=1 stops after the dry run + printed request.
set -u; DRY=${DRY:-0}; CAP=${CAP:-0.30}; BR=${BRANCH:-runpod-gpu}; SLUG=${SLUG:-named_Ben}; FIX=${FIX:-runpod/char_fix_brows.py}
BL=/tmp/blender-4.2.3-linux-x64/blender; OSR=$(cd "$(dirname "$0")/.." && pwd)
H=${RP_HANDLE:-custom-cred:82b568b8-93c9-412c-aa78-55b3b9ffc446@api.runpod.io}; API=https://api.runpod.io/v2
rp(){ pplx credentials run $H -- curl -s "$@"; }
D=${D:-/tmp/cf/char_fix}; mkdir -p $D; L=$D/run.log; log(){ echo "$(date -u +%H:%M:%S) $*" | tee -a $L; }
# 1 DRY RUN of the exact pod script
DW=$D/dryws; rm -rf $DW; mkdir -p $DW; DT=dry$RANDOM$RANDOM; DP=${DRY_PORT:-8767}
mkdir -p /tmp/hgs/addons; ln -sfn /tmp/hg/addon_off/HumGen3D /tmp/hgs/addons/HumGen3D
env DRYRUN=1 W=$DW KW_PORT=$DP DROP_TOKEN=$DT DRY_REPO=$OSR DRY_BL=$BL DRY_HGC=/tmp/hg/content DRY_HGS=/tmp/hgs SLUG=$SLUG FIX=$FIX \
    DRY_HDRI=${DRY_HDRI:?set DRY_HDRI to a local studio_small_09_2k.hdr} bash $OSR/runpod/char_fix_pod.sh > $D/dry_pod.log 2>&1 & DPID=$!
DU="http://127.0.0.1:$DP"; for i in $(seq 1 60); do curl -s -m 5 "$DU/status?t=$DT" | grep -q "drop server" && break; sleep 1; done
echo "none none" > $D/urls_dry.txt; c1=$(curl -s -m 60 -T $D/urls_dry.txt "$DU/up?t=$DT&n=urls.txt" -w '%{http_code}' -o /dev/null)
for i in $(seq 1 400); do curl -s -m 5 "$DU/status?t=$DT" | grep -qE "ALL DONE|FAILED" && break; sleep 3; done
curl -s -m 10 "$DU/status?t=$DT" > $D/dry_status.txt; c2=$(curl -s -m 300 -o $D/dry_result.tgz "$DU/out?t=$DT&n=result.tgz" -w '%{http_code}')
wait $DPID; kill $(cat $DW/recv.pid 2>/dev/null) 2>/dev/null
ok=1; for f in before_face_front.png after_face_front.png before_lab.png after_lab.png render.json fix.json; do tar tzf $D/dry_result.tgz 2>/dev/null | grep -q "r/$f" || { ok=0; log "dry missing $f"; }; done
grep -q "FAILED" $D/dry_status.txt && ok=0; grep -q "DRYRUN would run: runpodctl remove pod .*timer" $D/dry_status.txt || ok=0
[ "$c1" = 200 ] && [ "$c2" = 200 ] || ok=0
rm -rf $DW $D/dry_result.tgz
[ $ok = 1 ] || { log "DRY RUN FAILED - no pod rented"; cat $D/dry_status.txt | tee -a $L; exit 3; }
log "pod-script DRYRUN PASS: build, fix, before+after frame + Lab views, upload $c1, download $c2, self-remove timer printed"
# 2 money
BAL=$(rp $API/billing/balance | python3 -c "import json,sys;print(json.load(sys.stdin).get('balanceAmount',0))")
LIMUSD=$(python3 -c "print(round(min($CAP, $BAL - 0.05), 2))"); log "balance \$$BAL -> cap \$$LIMUSD"
python3 -c "import sys;sys.exit(0 if $LIMUSD >= 0.05 else 1)" || { log "CAP UNDER US\$0.05 - no pod"; exit 4; }
mkreq(){ python3 - "$1" "$2" "$(cat /tmp/rp_tok)" $3 "$BR" "$SLUG" "$FIX" <<'P'
import json,sys
g,cl,t,mm,br,slug,fix=sys.argv[1:8]
print(json.dumps({"name":"kw-char-fix","cloud":cl,"gpu":{"id":g,"count":1,"minVcpuCountPerGpu":4},
 "image":"runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04","disk":40,"ports":["8000/http"],
 "env":{"DROP_TOKEN":t,"BRANCH":br,"MAXMIN":mm,"SLUG":slug,"FIX":fix,"SAMPLES":"512","SKIN_SAMPLES":"256","NVIDIA_DRIVER_CAPABILITIES":"all"},
 "cmd":["bash","-c",f"curl -fsSL https://raw.githubusercontent.com/spsangha/oddloop-studio/{br}/runpod/char_fix_pod.sh -o /b.sh && bash /b.sh > /workspace_boot.log 2>&1"]}))
P
}
# cheapest suitable first; price guess per hour only sets the self-remove guard, the real cost is read back from the pod
GPUS=("NVIDIA GeForce RTX 4090|COMMUNITY|0.40" "NVIDIA GeForce RTX 4090|SECURE|0.70" "NVIDIA L40S|COMMUNITY|0.90" "NVIDIA L40S|SECURE|0.95" "NVIDIA RTX 6000 Ada Generation|COMMUNITY|0.80" "NVIDIA L40|SECURE|1.00")
if [ $DRY = 1 ]; then mkreq "NVIDIA GeForce RTX 4090" COMMUNITY 30 | python3 -c "import json,sys;d=json.load(sys.stdin);d['env']['DROP_TOKEN']='***';print(json.dumps(d))" | tee -a $L; log "DRY OK (no pod)"; exit 0; fi
rp $API/pods | python3 -c "import json,sys;d=json.load(sys.stdin);sys.exit(1 if d.get('pods') else 0)" || { log "A POD ALREADY EXISTS - one pod at a time, stop"; exit 6; }
ID=""; for e in "${GPUS[@]}"; do IFS='|' read -r g cl ph <<< "$e"
  MM=$(python3 -c "print(max(5, int($LIMUSD/$ph*60) - 2))"); mkreq "$g" $cl $MM > $D/pod.json
  R=$(rp -X POST $API/pods -H 'content-type: application/json' -d @$D/pod.json); ID=$(echo "$R" | python3 -c "import json,sys;print(json.load(sys.stdin).get('id') or '')" 2>/dev/null)
  [ -n "$ID" ] && { log "pod $ID $g $cl guard ${MM}min"; break; } || log "no $g $cl: $(echo $R | head -c 160)"
done; rm -f $D/pod.json
[ -z "$ID" ] && { log "NO MACHINE AVAILABLE"; exit 5; }
TS=$(date +%s); U="https://$ID-8000.proxy.runpod.net"; T=$(cat /tmp/rp_tok)
CPH=$(rp $API/pods/$ID | python3 -c "import json,sys;d=json.load(sys.stdin);print(d.get('costPerHr') or d.get('cost') or 0.7)" 2>/dev/null); LIM=$(python3 -c "print(int($LIMUSD/$CPH*3600) - 60)")
printf 'ID=%s\nU=%s\nTS=%s\nCPH=%s\nLIM=%s\n' $ID $U $TS $CPH $LIM > $D/session.env; log "cost/h \$$CPH, hard stop ${LIM}s"
term(){ for i in 1 2 3; do rp -X DELETE $API/pods/$ID -o /dev/null -w '%{http_code}\n' | tee -a $L; sleep 3
  rp $API/pods | python3 -c "import json,sys;d=json.load(sys.stdin);sys.exit(1 if d.get('pods') else 0)" && break; done
  log "terminated $ID after $(( $(date +%s) - TS ))s; pods now: $(rp $API/pods | head -c 200)"; }
up=0; for i in $(seq 1 200); do curl -s -m 10 "$U/status?t=$T" | grep -q "drop server" && { up=1; break; }; [ $(( $(date +%s) - TS )) -gt $LIM ] && break; sleep 3; done
[ $up = 1 ] || { log "pod never answered"; term; exit 7; }
: > $D/urls.txt
for a in Base_Humans_V4_1.hgpack Base_Hair_V4_1.hgpack Base_Clothes_V4_1.hgpack Base_Poses_V4_0.hgpack DPL_HGV4_Collab_V6_01.hgpack HumGen3D_V4_0_38.zip; do
  AID=$(gh api repos/spsangha/kw-assets/releases/tags/humgen-v4 -q ".assets[]|select(.name==\"$a\")|.id")
  LOC=$(GH_DEBUG=api timeout 40 gh api repos/spsangha/kw-assets/releases/assets/$AID -H "Accept: application/octet-stream" 2>&1 >/dev/null | grep -i "^< Location" | head -1 | sed 's/^< [Ll]ocation: //' | tr -d '\r')
  echo "$a $LOC" >> $D/urls.txt; done
log "links $(awk '{print $1, ($2 ~ /^https/ ? "ok" : "MISSING")}' $D/urls.txt | tr '\n' ' ')"
c=$(curl -s -m 60 -T $D/urls.txt "$U/up?t=$T&n=urls.txt" -w '%{http_code}' -o /dev/null); rm -f $D/urls.txt; log "links upload $c"
last=""; while true; do
  S=$(curl -s -m 15 "$U/status?t=$T"); n=$(echo "$S" | tail -1); [ "$n" != "$last" ] && { log "pod: $n"; last="$n"; }
  echo "$S" > $D/status.txt
  echo "$S" | grep -q "ALL DONE" && break
  echo "$S" | grep -qE "BUILD_FAILED|FIX_FAILED|RENDER_FAILED|NO GPU|HG INSTALL FAILED|DOWNLOAD FAILED" && { log "POD FAILURE"; break; }
  [ $(( $(date +%s) - TS )) -gt $LIM ] && { log "CAP REACHED - stopping"; break; }
  sleep 15; done
for i in 1 2 3; do c=$(curl -s -m 600 -o $D/result.tgz "$U/out?t=$T&n=result.tgz" -w '%{http_code}'); [ "$c" = 200 ] && tar tzf $D/result.tgz > /dev/null 2>&1 && break; sleep 5; done
log "download $c $(du -h $D/result.tgz 2>/dev/null | cut -f1)"
term
BAL2=$(rp $API/billing/balance | python3 -c "import json,sys;print(json.load(sys.stdin).get('balanceAmount',0))"); log "balance after \$$BAL2 (was \$$BAL)"
