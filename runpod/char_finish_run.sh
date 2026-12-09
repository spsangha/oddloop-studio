#!/bin/bash
# ONE COMMAND, ONE POD, ANY CHARACTER:  CHAR=f_young_hispanic NAME=Maya bash runpod/char_finish_run.sh
#   STAGE=v2 (default when <CHAR>_v2.blend does not exist: full finish from the base cast) | v3 (face/hair/brows/jeans pass on _v2)
#   DRY=1: the free pod-script dry run (always done first) and the pod request, but NO pod.   CAP=3.00 (US$ machine cap), KEEP=2.00 (min balance)
# Sandbox needs: /tmp/kw-assets (branch studio), /tmp/rp_tok, the RunPod credential handle, Blender at /tmp/blender-4.2.3-linux-x64.
set -u
export SESSION=${SESSION:-0}; CHAR=${CHAR:?CHAR=<slot file stem>}; NAME=${NAME:?NAME=<Name>}; DRY=${DRY:-0}; CAP=${CAP:-3.00}; KEEP=${KEEP:-2.00}
KA=/tmp/kw-assets/humgen; BL=/tmp/blender-4.2.3-linux-x64/blender; OSR=$(cd "$(dirname "$0")/.." && pwd); BR=${BRANCH:-runpod-gpu}
if [ -z "${STAGE:-}" ]; then [ -f $KA/cast/${CHAR}_v2.blend ] && STAGE=v3 || STAGE=v2; fi
if [ $STAGE = v3 ]; then SRC=${CHAR}_v2; OUTB=${CHAR}_v3; else SRC=$CHAR; OUTB=${CHAR}_v2; fi
[ -n "${OUT_STEM:-}" ] && OUTB=$OUT_STEM   # e.g. m_young_caucasian_v3_1
H=${RP_HANDLE:-custom-cred:82b568b8-93c9-412c-aa78-55b3b9ffc446@api.runpod.io}; API=https://api.runpod.io/v2
rp(){ pplx credentials run $H -- curl -s "$@"; }
D=/tmp/cf/$CHAR; mkdir -p $D; L=$D/run.log; : > $L; log(){ echo "$(date -u +%H:%M:%S) $*" | tee -a $L; }
log "$NAME ($CHAR) stage $STAGE: $SRC -> $OUTB  dry=$DRY cap=\$$CAP keep=\$$KEEP"
[ -f $KA/cast/$SRC.blend ] || { log "missing $KA/cast/$SRC.blend"; exit 2; }
# 1 FREE DRY RUN of the exact pod script (owner rule 9 Dec 22:23): DRYRUN=1 char_finish_pod.sh in the sandbox,
#   CPU, 1 view, 8 samples, tiny res: build + saved scene + render + status + drop server upload/download + timer (printed).
DW=$D/dryws; rm -rf $DW; mkdir -p $DW; DT=dry$RANDOM$RANDOM; DP=${DRY_PORT:-8765}
(cd $D && tar czf $D/dry_kwa.tgz -C /tmp/kw-assets humgen/cast/$SRC.blend)
env DRYRUN=1 W=$DW KW_PORT=$DP DROP_TOKEN=$DT DRY_REPO=$OSR DRY_BL=$BL DRY_TEX=${DRY_TEX:-/tmp/bf/tex} DRY_PHTEX=${DRY_TEX:-/tmp/bf/tex} DRY_KA=$KA \
    SESSION=${SESSION:-0} BF_RES=1k BF_HRES=1k BRANCH=$BR CHAR=$CHAR SRC=$SRC STAGE=$STAGE OUTB=$OUTB MAXMIN=1 \
    bash $OSR/runpod/char_finish_pod.sh > $D/dry_pod.log 2>&1 & DPID=$!
DU="http://127.0.0.1:$DP"; for i in $(seq 1 60); do curl -s -m 5 "$DU/status?t=$DT" | grep -q "drop server" && break; sleep 1; done
c=$(curl -s -m 300 -T $D/dry_kwa.tgz "$DU/up?t=$DT&n=kwa.tgz" -w '%{http_code}' -o /dev/null); rm -f $D/dry_kwa.tgz; log "dry upload $c"
RN=result.tgz; [ "${SESSION:-0}" = 1 ] && RN=t_dry.tgz
for i in $(seq 1 360); do curl -s -m 5 "$DU/status?t=$DT" | grep -qE "DONE|NO GPU|DRYRUN session|FAILED" && break; sleep 5; done
curl -s -m 10 "$DU/status?t=$DT" > $D/dry_status.txt; c2=$(curl -s -m 300 -o $D/dry_result.tgz "$DU/out?t=$DT&n=$RN" -w '%{http_code}')
wait $DPID; kill $(cat $DW/recv.pid 2>/dev/null) 2>/dev/null
ok=1
if [ "${SESSION:-0}" = 1 ]; then tar tzf $D/dry_result.tgz 2>/dev/null | grep -q "06_face.png" || ok=0
  grep -q "DRYRUN session: tune ok" $D/dry_status.txt || ok=0; grep -q "gpu warm-up (during upload)" $D/dry_status.txt || ok=0
else tar tzf $D/dry_result.tgz 2>/dev/null | grep -q "^r/01_front.png" || ok=0
  grep -q "DONE result.tgz" $D/dry_status.txt || ok=0; grep -q "built once" $D/dry_status.txt || ok=0; fi
grep -q "DRYRUN would run: runpodctl remove pod .*timer" $D/dry_status.txt || ok=0; [ "$c" = 200 ] && [ "$c2" = 200 ] || ok=0
log "dry $(grep -o 'SCENECHK.*' $D/dry_status.txt)"
cp $D/dry_status.txt $D/dry_status_last.txt; rm -rf $DW $D/dry_result.tgz
[ $ok = 1 ] || { log "DRY RUN OF POD SCRIPT FAILED (upload $c, download $c2) - no pod rented; see $D/dry_status.txt $D/dry_pod.log"; cat $D/dry_status.txt | tee -a $L; exit 3; }
log "pod-script dry run PASS: build, saved scene, 1 frame, status, upload $c, download $c2, self-remove timer printed"
# 2 money: cap = min(CAP, balance - KEEP)
BAL=$(rp $API/billing/balance | python3 -c "import json,sys;print(json.load(sys.stdin).get('balanceAmount',0))")
LIMUSD=$(python3 -c "print(round(min($CAP, $BAL - $KEEP), 2))"); log "balance \$$BAL -> machine cap \$$LIMUSD"
python3 -c "import sys;sys.exit(0 if $LIMUSD > 0.5 else 1)" || { log "NOT ENOUGH BALANCE"; exit 4; }
# 3 cast pack (only this character)
(cd /tmp/kw-assets && tar czf /tmp/kwa_$CHAR.tgz humgen/cast/$SRC.blend humgen/tex humgen/drape); log "pack $(du -h /tmp/kwa_$CHAR.tgz | cut -f1)"
mkreq(){ python3 - "$1" $2 "$(cat /tmp/rp_tok)" $3 "$BR" "$CHAR" "$SRC" "$STAGE" "$OUTB" <<'P'
import json,sys
g,v,t,mm,br,ch,src,stg,outb=sys.argv[1],int(sys.argv[2]),*sys.argv[3:]
print(json.dumps({"name":f"kw-finish-{ch}","cloud":"SECURE","gpu":{"id":g,"count":1,"minVcpuCountPerGpu":v},
 "image":"runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04","disk":60,"ports":["8000/http"],
 "env":{"DROP_TOKEN":t,"BRANCH":br,"CHAR":ch,"SRC":src,"STAGE":stg,"OUTB":outb,"TH":"16","NW":"6","MAXMIN":mm,"SAMPLES":"512","SESSION":__import__("os").environ.get("SESSION","0"),"NVIDIA_DRIVER_CAPABILITIES":"all"},
 "cmd":["bash","-c",f"curl -fsSL https://raw.githubusercontent.com/spsangha/oddloop-studio/{br}/runpod/char_finish_pod.sh -o /b.sh && bash /b.sh > /workspace_boot.log 2>&1"]}))
P
}
GPUS=("NVIDIA H100 80GB HBM3" "NVIDIA H200" "NVIDIA RTX 6000 Ada Generation" "NVIDIA L40S" "NVIDIA H100 PCIe" "NVIDIA GeForce RTX 4090")
price(){ case "$1" in *H200*) echo 5.0;; *H100*) echo 4.4;; *4090*) echo 0.7;; *) echo 1.0;; esac; }
if [ $DRY = 1 ]; then mkreq "${GPUS[0]}" 32 30 | python3 -c "import json,sys;d=json.load(sys.stdin);d['env']['DROP_TOKEN']='***';print(json.dumps(d))" | tee -a $L
  rm -f /tmp/kwa_$CHAR.tgz; log "DRY RUN OK (no pod rented)"; exit 0; fi
# 4 ONE pod: best Secure GPU first, most vCPUs first
ID=""; for v in 32 24 16; do for g in "${GPUS[@]}"; do
  MM=$(python3 -c "print(int($LIMUSD/$(price "$g")*60))"); mkreq "$g" $v $MM > $D/pod.json
  R=$(rp -X POST $API/pods -H 'content-type: application/json' -d @$D/pod.json); ID=$(echo "$R" | python3 -c "import json,sys;print(json.load(sys.stdin).get('id') or '')" 2>/dev/null)
  [ -n "$ID" ] && { log "pod $ID $g vcpu>=$v guard ${MM}min"; break 2; }
done; done
[ -z "$ID" ] && { log "NO MACHINE AVAILABLE"; exit 5; }
TS=$(date +%s); U="https://$ID-8000.proxy.runpod.net"; T=$(cat /tmp/rp_tok); echo $ID > $D/pod_id
CPH=$(rp $API/pods/$ID | python3 -c "import json,sys;print(json.load(sys.stdin).get('cost') or 4.4)" 2>/dev/null); LIM=$(python3 -c "print(int($LIMUSD/$CPH*3600))"); log "cost/h \$$CPH, hard stop after ${LIM}s"
end(){ rp -X POST $API/pods/$ID/action -H 'content-type: application/json' -d '{"action":"terminate"}' >/dev/null 2>&1; rp -X DELETE $API/pods/$ID >/dev/null 2>&1
       sleep 5; log "terminated after $(( $(date +%s) - TS ))s; pods now: $(rp $API/pods | head -c 100)"; }
for i in $(seq 1 120); do curl -s -m 10 "$U/status?t=$T" | grep -q "drop server" && break; sleep 3; done
for i in 1 2 3; do c=$(curl -s -m 900 -T /tmp/kwa_$CHAR.tgz "$U/up?t=$T&n=kwa.tgz" -w '%{http_code}' -o /dev/null); log "upload $c"; [ "$c" = 200 ] && break; sleep 5; done
rm -f /tmp/kwa_$CHAR.tgz
if [ "${SESSION:-0}" = 1 ]; then printf 'ID=%s\nU=%s\nTS=%s\nCPH=%s\nLIM=%s\nSRC=%s\nOUTB=%s\n' $ID $U $TS $CPH $LIM $SRC $OUTB > $D/session.env
  log "SESSION pod $ID up; drive it with runpod/char_session.sh (tune/get/finals/end)"; exit 0; fi
while :; do s=$(curl -s -m 10 "$U/status?t=$T"); echo "$s" | grep -qE "DONE|NO GPU" && break
  if [ $(( $(date +%s) - TS )) -gt $(( LIM - 150 )) ]; then log "MONEY CAP: packing what is done"
    rp -X POST $API/pods/$ID/exec -H 'content-type: application/json' -d "{\"command\":[\"bash\",\"-c\",\"cd /workspace && pkill -f blender-4; tar czf out/result.tgz r kwa/humgen/cast/$OUTB.blend *.log status.txt\"]}" >/dev/null; sleep 15; break; fi
  sleep 15; done
curl -s -m 10 "$U/status?t=$T" > $D/pod_status.txt
curl -s -m 900 -o $D/result.tgz "$U/out?t=$T&n=result.tgz"; log "download $(du -h $D/result.tgz | cut -f1)"
end
log "machine seconds $(( $(date +%s) - TS )) at \$$CPH/h; balance $(rp $API/billing/balance)"
# 5 unpack, sheet, save (private assets repo; not the default until the owner approves)
tar xzf $D/result.tgz -C $D && rm $D/result.tgz
DAY=$(date +%Y-%m-%d); NL=$(echo $NAME | tr A-Z a-z); S=/tmp/kw-assets/studio/${NL}_${STAGE}_finish_$DAY; mkdir -p $S
python3 $OSR/runpod/ben_finish_sheet.py $D/r $S/${NL}_${STAGE}_views_sheet.jpg 270 5 && log "sheet $S"
python3 -c "
import glob,os
from PIL import Image
for f in sorted(glob.glob('$D/r/*.png')): Image.open(f).convert('RGB').save('$S/'+os.path.basename(f)[:-4]+'.jpg',quality=92)"
cp $D/pod_status.txt $S/ 2>/dev/null; cp $D/kwa/humgen/cast/$OUTB.blend $KA/cast/ 2>/dev/null; cp -n $D/ph/*.jpg $KA/tex/ 2>/dev/null
$BL -b $KA/cast/$OUTB.blend --python-expr "
import bpy,os
for i in bpy.data.images:
    if i.filepath.startswith('/workspace/'): i.filepath='//../tex/'+os.path.basename(i.filepath)
bpy.ops.wm.save_mainfile(compress=True)" > /dev/null 2>&1; rm -f $KA/cast/$OUTB.blend1
log "ALL DONE (saved under $S; commit with git in /tmp/kw-assets)"
