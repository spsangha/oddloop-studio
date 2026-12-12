#!/bin/bash
# HK Unlocked render library on ONE RunPod pod (Blender 4.2, Cycles/OptiX).
#   DRYRUN=1 bash runpod/hk_batch/run.sh   free sandbox check of the EXACT pod script (CPU, tiny res, 2 frames, 2 subjects)
#   bash runpod/hk_batch/run.sh            dry run first, then ONE H100 Secure pod; streams every finished subject to
#                                          kw-assets hk/renders_<date>/<subject>/ (one commit per subject), then
#                                          terminates the pod and confirms it is gone.
# Money: cap = min(CAP, balance - KEEP_RUN); stops early if balance < STOP_BAL. Never touches other pods.
set -u
DRYRUN=${DRYRUN:-0}; CAP=${CAP:-3.50}; KEEP_RUN=${KEEP_RUN:-2.50}; STOP_BAL=${STOP_BAL:-2.50}; BR=${BRANCH:-runpod-gpu}
CPH_EST=${CPH_EST:-4.4}; DEST=${DEST:-hk/renders_2026-12-12}; PAR=${PAR:-3}
H=$(cd "$(dirname "$0")" && pwd); OSR=$(cd $H/../.. && pwd); BL=${BL:-/tmp/blender-4.2.3-linux-x64/blender}
RH=${RP_HANDLE:-custom-cred:82b568b8-93c9-412c-aa78-55b3b9ffc446@api.runpod.io}; API=https://api.runpod.io/v2
rp(){ pplx credentials run $RH -- curl -s "$@"; }
D=${D:-/tmp/hkb_run}; mkdir -p $D; L=$D/run.log; log(){ echo "$(date -u +%H:%M:%S) $*" | tee -a $L; }
TOKF=/tmp/hkb_tok; [ -s $TOKF ] || python3 -c "import secrets;print(secrets.token_hex(16))" > $TOKF; T=$(cat $TOKF)

# ---------------------------------------------------------------- 1 DRY RUN (always first)
DW=$D/dryws; rm -rf $DW; mkdir -p $DW; DT=dry$RANDOM$RANDOM; DP=${DRY_PORT:-8771}; T1=$(date +%s)
env DRYRUN=1 W=$DW KW_PORT=$DP DROP_TOKEN=$DT DRY_REPO=$OSR DRY_BL=$BL DRY_DATA=${DRY_DATA:-} MAXMIN=1 LOOP_ONLY=${LOOP_ONLY:-0} ${ONLY:+ONLY="$ONLY"} \
    nice -n 15 bash $H/pod.sh > $D/dry_pod.log 2>&1 & DPID=$!
DU="http://127.0.0.1:$DP"; for i in $(seq 1 60); do curl -s -m 5 "$DU/status?t=$DT" | grep -q "drop server" && break; sleep 1; done
for i in $(seq 1 120); do grep -qE "DONE|NO GPU" $DW/status.txt 2>/dev/null && break; sleep 3; done
c=$(curl -s -m 30 -o $D/dry_sheet.jpg "$DU/out?t=$DT&n=contact_sheet.jpg" -w '%{http_code}')
c2=$(curl -s -m 30 -o $D/dry_index.json "$DU/out?t=$DT&n=index.json" -w '%{http_code}')
wait $DPID; kill $(cat $DW/recv.pid 2>/dev/null) 2>/dev/null
ok=1; [ "$c" = 200 ] && [ "$c2" = 200 ] || ok=0
for s in $(python3 -c "import json;print(' '.join(json.load(open('$D/dry_index.json'))['order']))" 2>/dev/null); do
  FL="still.png pass_normal.exr pass_depth.exr pass_index.exr pass_albedo.png meta.json thumb.jpg"; [ "${LOOP_ONLY:-0}" = 1 ] && FL="meta.json thumb.jpg"
  for f in $FL; do
    [ -f $DW/out/${s}__$f ] || { ok=0; log "dry missing ${s}__$f"; }; done
  [ -s $DW/out/${s}__loop.mp4 ] || { ok=0; log "dry empty mp4 $s"; }
  python3 -c "import json;import sys;sys.exit(0 if json.load(open('$DW/out/${s}__meta.json'))['loop']['frames']==2 else 1)" || { ok=0; log "dry loop frames wrong $s"; }
done
grep -q FAILED $DW/status.txt && ok=0; grep -q "DRYRUN would run: runpodctl remove pod" $DW/status.txt || ok=0
cp $DW/status.txt $D/dry_status.txt; rm -rf $DW
[ $ok = 1 ] || { log "DRY RUN FAILED - no pod rented"; cat $D/dry_status.txt | tee -a $L; exit 3; }
log "pod-script DRYRUN PASS in $(( $(date +%s) - T1 ))s: $(grep -c READY $D/dry_status.txt) subjects, passes + 2-frame loops, sheet, self-remove printed"
[ $DRYRUN = 1 ] && exit 0

# ---------------------------------------------------------------- 2 money
bal(){ rp $API/billing/balance | python3 -c "import json,sys;print(json.load(sys.stdin).get('balanceAmount',0))"; }
BAL=$(bal); LIMUSD=$(python3 -c "print(round(min($CAP, $BAL - $KEEP_RUN), 2))"); log "balance \$$BAL -> machine cap \$$LIMUSD"
python3 -c "import sys;sys.exit(0 if $LIMUSD > 0.8 else 1)" || { log "NOT ENOUGH BALANCE"; exit 4; }
MAXMIN=$(python3 -c "print(int($LIMUSD/$CPH_EST*60))"); RENDER_MIN=$(( MAXMIN - 9 ))
mkreq(){ python3 - "$1" $2 "$T" $MAXMIN $RENDER_MIN "$BR" $PAR <<'P'
import json,sys,os
g,v,t,mm,rm,br,par=sys.argv[1],int(sys.argv[2]),*sys.argv[3:]
print(json.dumps({"name":"hk-render-library","cloud":"SECURE","gpu":{"id":g,"count":1,"minVcpuCountPerGpu":v},
 "image":"runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04","disk":60,"ports":["8000/http"],
 "env":{"DROP_TOKEN":t,"BRANCH":br,"MAXMIN":mm,"RENDER_MIN":rm,"PAR":par,"LOOP_ONLY":os.environ.get("LOOP_ONLY","0"),**({"ONLY":os.environ["ONLY"]} if os.environ.get("ONLY") else {}),"NVIDIA_DRIVER_CAPABILITIES":"all"},
 "cmd":["bash","-c",f"curl -fsSL https://raw.githubusercontent.com/spsangha/oddloop-studio/{br}/runpod/hk_batch/pod.sh -o /b.sh && bash /b.sh > /workspace_boot.log 2>&1"]}))
P
}
# ---------------------------------------------------------------- 3 ONE pod
ID=""; for v in 16 12 8; do for g in "NVIDIA H100 80GB HBM3" "NVIDIA H100 PCIe" "NVIDIA H100 NVL"; do
  mkreq "$g" $v > $D/pod.json
  R=$(rp -X POST $API/pods -H 'content-type: application/json' -d @$D/pod.json); ID=$(echo "$R" | python3 -c "import json,sys;print(json.load(sys.stdin).get('id') or '')" 2>/dev/null)
  [ -n "$ID" ] && { log "pod $ID $g vcpu>=$v self-remove ${MAXMIN}min render window ${RENDER_MIN}min"; break 2; } || log "no $g vcpu $v: $(echo $R | head -c 150)"
done; done
rm -f $D/pod.json
[ -z "$ID" ] && { log "NO MACHINE AVAILABLE"; exit 5; }
TS=$(date +%s); U="https://$ID-8000.proxy.runpod.net"; echo $ID > $D/pod_id
CPH=$(rp $API/pods/$ID | python3 -c "import json,sys;print(json.load(sys.stdin).get('cost') or $CPH_EST)" 2>/dev/null); LIM=$(python3 -c "print(int($LIMUSD/$CPH*3600))")
log "cost/h \$$CPH, hard stop ${LIM}s"
kill_pod(){ rp -X POST $API/pods/$ID/action -H 'content-type: application/json' -d '{"action":"terminate"}' > /dev/null 2>&1
  rp -X DELETE $API/pods/$ID > /dev/null 2>&1; sleep 5
  if rp $API/pods | grep -q "\"$ID\""; then log "pod $ID still listed - retry"; rp -X DELETE $API/pods/$ID > /dev/null 2>&1; sleep 8; fi
  rp $API/pods | grep -q "\"$ID\"" && log "WARNING pod $ID STILL LISTED" || log "pod $ID terminated and gone"; }
# ---------------------------------------------------------------- 4 stream results -> kw-assets
DL=$D/dl; mkdir -p $DL; : > $D/got.txt; LASTB=$TS; STOP=""
fetch_subject(){  # $1 = status READY line
  s=$(echo "$1" | awk '{print $3}'); files=$(echo "$1" | grep -o "${s}__[^ ]*")
  grep -qx "$s" $D/got.txt && return; mkdir -p $DL/$s; args=""
  for f in $files; do
    for k in 1 2 3; do c=$(curl -s -m 300 -o $DL/$s/${f#${s}__} "$U/out?t=$T&n=$f" -w '%{http_code}'); [ "$c" = 200 ] && break; sleep 3; done
    [ "$c" = 200 ] && args="$args $DL/$s/${f#${s}__}" || log "download FAILED $f ($c)"
  done
  if TMPD=$D DEL=1 python3 $H/up_kwa.py $DEST/$s "HK render library: $s (still, data passes, seamless loop)" $args >> $L 2>&1; then
    echo $s >> $D/got.txt; log "kw-assets <- $s ($(echo $args | wc -w) files)"
  else log "UPLOAD FAILED $s"; fi
  rm -rf $DL/$s
}
while true; do
  S=$(curl -s -m 15 "$U/status?t=$T"); NOW=$(date +%s)
  echo "$S" | grep "READY" | while read -r line; do fetch_subject "$line"; done
  echo "$S" | grep -qE " DONE |NO GPU" && { STOP=done; break; }
  [ $(( NOW - TS )) -gt $LIM ] && { STOP="hard stop"; break; }
  if [ $(( NOW - LASTB )) -gt 300 ]; then LASTB=$NOW; B2=$(bal); log "balance \$$B2 | $(echo "$S" | tail -1)"
    python3 -c "import sys;sys.exit(0 if $B2 < $STOP_BAL else 1)" && { STOP="balance"; break; }; fi
  sleep 20
done
log "stop: $STOP after $(( $(date +%s) - TS ))s"
S=$(curl -s -m 15 "$U/status?t=$T"); echo "$S" > $D/pod_status.txt
echo "$S" | grep "READY" | while read -r line; do fetch_subject "$line"; done
for f in contact_sheet.jpg index.json; do curl -s -m 120 -o $DL/$f "$U/out?t=$T&n=$f"; done
cp $D/pod_status.txt $DL/pod_status.txt; cp $H/LICENCES.md $H/HK_LIBRARY_LIST.md $DL/ 2>/dev/null
[ -s $DL/contact_sheet.jpg ] && ffmpeg -loglevel error -y -i $DL/contact_sheet.jpg -vf "scale='min(1600,iw)':-2" -q:v 4 /tmp/hkb_sheet.jpg
TMPD=$D DEL=1 python3 $H/up_kwa.py $DEST "HK render library: contact sheet, index, status, licences" $(find $DL -maxdepth 1 -type f | tr "\n" " ") >> $L 2>&1 && log "kw-assets <- sheet/index"
# ---------------------------------------------------------------- 5 terminate + confirm
kill_pod
B3=$(bal); log "balance after \$$B3 (start \$$BAL); pod time $(( $(date +%s) - TS ))s at \$$CPH/h"
