#!/bin/bash
# Pure-HumGen comparison on ONE pod:  bash runpod/hg_best_run.sh      (DRY=1: dry run + pod request only)
#   1 free DRYRUN of hg_best_pod.sh in the sandbox (owner rule)  2 cap = min(CAP, balance-KEEP)  3 ONE Secure pod
#   4 upload v3.1 cast + tex, then short-lived (5 min) HG pack links  5 session.env for char_session.sh (CHAR=hg_best)
set -u; DRY=${DRY:-0}; CAP=${CAP:-1.50}; KEEP=${KEEP:-2.00}; BR=${BRANCH:-runpod-gpu}
KA=/tmp/kw-assets/humgen; BL=/tmp/blender-4.2.3-linux-x64/blender; OSR=$(cd "$(dirname "$0")/.." && pwd)
H=${RP_HANDLE:-custom-cred:82b568b8-93c9-412c-aa78-55b3b9ffc446@api.runpod.io}; API=https://api.runpod.io/v2
rp(){ pplx credentials run $H -- curl -s "$@"; }
D=/tmp/cf/hg_best; mkdir -p $D; L=$D/run.log; : > $L; log(){ echo "$(date -u +%H:%M:%S) $*" | tee -a $L; }
SRCB=humgen/cast/m_young_caucasian_v3_1.blend
# 1 DRY RUN of the exact pod script
DW=$D/dryws; rm -rf $DW; mkdir -p $DW; DT=dry$RANDOM$RANDOM; DP=${DRY_PORT:-8766}
mkdir -p /tmp/hgs/addons; ln -sfn /tmp/hg/addon_off/HumGen3D /tmp/hgs/addons/HumGen3D
env DRYRUN=1 W=$DW KW_PORT=$DP DROP_TOKEN=$DT DRY_REPO=$OSR DRY_BL=$BL DRY_HGC=/tmp/hg/content DRY_HGS=/tmp/hgs \
    DRY_HDRI=${DRY_HDRI:-/tmp/bf/tex/killesberg_park_2k.hdr} MAXMIN=1 bash $OSR/runpod/hg_best_pod.sh > $D/dry_pod.log 2>&1 & DPID=$!
DU="http://127.0.0.1:$DP"; for i in $(seq 1 60); do curl -s -m 5 "$DU/status?t=$DT" | grep -q "drop server" && break; sleep 1; done
(cd /tmp/kw-assets && tar czf $D/dry_kwa.tgz $SRCB) ; c=$(curl -s -m 300 -T $D/dry_kwa.tgz "$DU/up?t=$DT&n=kwa.tgz" -w '%{http_code}' -o /dev/null); rm -f $D/dry_kwa.tgz
echo "none none" > $D/urls_dry.txt; c1=$(curl -s -m 60 -T $D/urls_dry.txt "$DU/up?t=$DT&n=urls.txt" -w '%{http_code}' -o /dev/null)
log "dry uploads $c $c1"
for i in $(seq 1 400); do curl -s -m 5 "$DU/status?t=$DT" | grep -qE "DONE|FAILED" && break; sleep 5; done
sleep 2; curl -s -m 10 "$DU/status?t=$DT" > $D/dry_status.txt; c2=$(curl -s -m 300 -o $D/dry_result.tgz "$DU/out?t=$DT&n=result.tgz" -w '%{http_code}')
wait $DPID; kill $(cat $DW/recv.pid 2>/dev/null) 2>/dev/null
ok=1; for m in v31 pure best best2; do for v in face_front face_34 body_front; do tar tzf $D/dry_result.tgz 2>/dev/null | grep -q "r/${m}_$v.png" || { ok=0; log "dry missing ${m}_$v"; }; done; done
grep -q "FAILED" $D/dry_status.txt && ok=0; grep -q "DRYRUN would run: runpodctl remove pod .*timer" $D/dry_status.txt || ok=0
[ "$c" = 200 ] && [ "$c1" = 200 ] && [ "$c2" = 200 ] || ok=0
mkdir -p $D/dry && tar xzf $D/dry_result.tgz -C $D/dry 2>/dev/null; rm -rf $DW $D/dry_result.tgz $D/dry/r/*.blend
[ $ok = 1 ] || { log "DRY RUN FAILED - no pod rented"; cat $D/dry_status.txt | tee -a $L; exit 3; }
log "pod-script DRYRUN PASS: 4 builds, 12 frames, uploads, download, self-remove timer printed"
# 2 money
BAL=$(rp $API/billing/balance | python3 -c "import json,sys;print(json.load(sys.stdin).get('balanceAmount',0))")
LIMUSD=$(python3 -c "print(round(min($CAP, $BAL - $KEEP), 2))"); log "balance \$$BAL -> machine cap \$$LIMUSD"
python3 -c "import sys;sys.exit(0 if $LIMUSD > 0.5 else 1)" || { log "NOT ENOUGH BALANCE"; exit 4; }
mkreq(){ python3 - "$1" $2 "$(cat /tmp/rp_tok)" $3 "$BR" <<'P'
import json,sys
g,v,t,mm,br=sys.argv[1],int(sys.argv[2]),*sys.argv[3:]
print(json.dumps({"name":"kw-hg-best","cloud":"SECURE","gpu":{"id":g,"count":1,"minVcpuCountPerGpu":v},
 "image":"runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04","disk":60,"ports":["8000/http"],
 "env":{"DROP_TOKEN":t,"BRANCH":br,"MAXMIN":mm,"SAMPLES":"512","NVIDIA_DRIVER_CAPABILITIES":"all"},
 "cmd":["bash","-c",f"curl -fsSL https://raw.githubusercontent.com/spsangha/oddloop-studio/{br}/runpod/hg_best_pod.sh -o /b.sh && bash /b.sh > /workspace_boot.log 2>&1"]}))
P
}
GPUS=("NVIDIA H100 80GB HBM3")
if [ $DRY = 1 ]; then mkreq "${GPUS[0]}" 16 20 | python3 -c "import json,sys;d=json.load(sys.stdin);d['env']['DROP_TOKEN']='***';print(json.dumps(d))" | tee -a $L; log "DRY OK (no pod)"; exit 0; fi
# 3 ONE pod (H100 SXM, Secure)
ID=""; for v in 16 12 8; do for g in "${GPUS[@]}"; do
  MM=$(python3 -c "print(int($LIMUSD/3.2*60))"); mkreq "$g" $v $MM > $D/pod.json
  R=$(rp -X POST $API/pods -H 'content-type: application/json' -d @$D/pod.json); ID=$(echo "$R" | python3 -c "import json,sys;print(json.load(sys.stdin).get('id') or '')" 2>/dev/null)
  [ -n "$ID" ] && { log "pod $ID $g vcpu>=$v guard ${MM}min"; break 2; } || log "no $g vcpu $v: $(echo $R | head -c 150)"
done; done
[ -z "$ID" ] && { log "NO MACHINE AVAILABLE"; exit 5; }
TS=$(date +%s); U="https://$ID-8000.proxy.runpod.net"; T=$(cat /tmp/rp_tok)
CPH=$(rp $API/pods/$ID | python3 -c "import json,sys;print(json.load(sys.stdin).get('cost') or 3.2)" 2>/dev/null); LIM=$(python3 -c "print(int($LIMUSD/$CPH*3600))")
printf 'ID=%s\nU=%s\nTS=%s\nCPH=%s\nLIM=%s\nSRC=hg\nOUTB=hg\n' $ID $U $TS $CPH $LIM > $D/session.env; log "cost/h \$$CPH, hard stop ${LIM}s"
for i in $(seq 1 150); do curl -s -m 10 "$U/status?t=$T" | grep -q "drop server" && break; sleep 3; done
(cd /tmp/kw-assets && tar czf /tmp/kwa_hg.tgz $SRCB "humgen/tex/Male 03.png" humgen/tex/male_skin_norm_4k.png humgen/tex/male_skin_rough_spec_cavity_4k.png humgen/tex/Teeth* humgen/tex/aged_* humgen/tex/*_2k.jpg)
log "pack $(du -h /tmp/kwa_hg.tgz | cut -f1)"
for i in 1 2 3; do c=$(curl -s -m 900 -T /tmp/kwa_hg.tgz "$U/up?t=$T&n=kwa.tgz" -w '%{http_code}' -o /dev/null); log "upload $c"; [ "$c" = 200 ] && break; sleep 5; done; rm -f /tmp/kwa_hg.tgz
# 4 short-lived pack links (signed S3 redirects, ~5 min; no token leaves the sandbox)
: > $D/urls.txt
for a in Base_Humans_V4_1.hgpack Base_Hair_V4_1.hgpack Base_Clothes_V4_1.hgpack Base_Poses_V4_0.hgpack HumGen3D_V4_0_38.zip; do
  AID=$(gh api repos/spsangha/kw-assets/releases/tags/humgen-v4 -q ".assets[]|select(.name==\"$a\")|.id")
  LOC=$(curl -s -o /dev/null -w '%{redirect_url}' -H "Authorization: Bearer $(gh auth token)" -H "Accept: application/octet-stream" https://api.github.com/repos/spsangha/kw-assets/releases/assets/$AID)
  echo "$a $LOC" >> $D/urls.txt; done
log "links $(awk '{print $1, ($2 ~ /^https/ ? "ok" : "MISSING")}' $D/urls.txt | tr '\n' ' ')"
c=$(curl -s -m 60 -T $D/urls.txt "$U/up?t=$T&n=urls.txt" -w '%{http_code}' -o /dev/null); rm -f $D/urls.txt; log "links upload $c"
log "SESSION pod $ID up; poll: CHAR=hg_best bash runpod/char_session.sh status; end: CHAR=hg_best bash runpod/char_session.sh end"
