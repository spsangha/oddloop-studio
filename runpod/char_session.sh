#!/bin/bash
# Drive ONE live RunPod session started by: SESSION=1 CHAR=.. NAME=.. bash runpod/char_finish_run.sh
#   bash runpod/char_session.sh tune <tag> "<K=V ...>"   -> renders 4 test views on the pod, downloads, Lab lock, test sheet
#   bash runpod/char_session.sh finals "<K=V ...>"       -> 18 views + 2x faces on the same pod, downloads result.tgz
#   bash runpod/char_session.sh status | cost | end     -> end = download-first already done, terminate, confirm, balance
set -u; CHAR=${CHAR:-m_young_caucasian}; D=/tmp/cf/$CHAR; source $D/session.env; T=$(cat /tmp/rp_tok)
H=${RP_HANDLE:-custom-cred:82b568b8-93c9-412c-aa78-55b3b9ffc446@api.runpod.io}; API=https://api.runpod.io/v2; OSR=$(cd "$(dirname "$0")/.." && pwd)
rp(){ pplx credentials run $H -- curl -s "$@"; }
REF=${REF:-/tmp/kw-assets/studio/ben_finish_2026-12-09}
px(){ local X=$(mktemp $D/x_XXXX.json); python3 -c "import json,sys;print(json.dumps({'command':['bash','-c',sys.argv[1]]}))" "$1" > $X; rp -X POST $API/pods/$ID/exec -H 'content-type: application/json' -d @$X; rm -f $X; }
cost(){ python3 -c "import time;s=time.time()-$TS;print('elapsed %ds, ~US\$%.2f at \$$CPH/h, hard stop %ds' % (s, s*$CPH/3600, $LIM))"; }
case $1 in
status) curl -s -m 10 "$U/status?t=$T" | tail -${2:-8}; cost;;
cost) cost;;
tune) TAG=$2; KV=$3
  [ "${ATTACH:-0}" = 1 ] || px "cd /workspace && git -C repo pull -q && export CHAR=$CHAR SRC=$SRC && setsid nohup bash repo/runpod/char_tune.sh $TAG '$KV' > tune_$TAG.log 2>&1 < /dev/null \& disown; sleep 2" > /dev/null
  until curl -s -m 10 "$U/status?t=$T" | grep -qE "TUNE $TAG (done|BUILD FAILED)"; do sleep 5; done
  curl -s -m 10 "$U/status?t=$T" | grep "TUNE $TAG"
  O=$D/t/$TAG; mkdir -p $O; curl -s -m 300 "$U/out?t=$T&n=t_$TAG.tgz" | tar xz -C $O
  python3 $OSR/runpod/char_lab.py $REF/06_face.jpg $O/06_face.png $REF/15_hair.jpg $O/15_hair.png | tee $O/lab.txt
  python3 $OSR/runpod/char_test_sheet.py $O "$TAG: $KV" && echo "sheet $O/sheet.jpg"; cost;;
finals) KV=$2
  px "cd /workspace && git -C repo pull -q && rm -rf r lock && export CHAR=$CHAR SRC=$SRC STAGE=v3 OUTB=$OUTB TH=16 NW=6 SAMPLES=512 $KV && setsid nohup bash -c 'source repo/runpod/char_finish_render.sh' > finals.log 2>&1 < /dev/null \& disown; sleep 2" > /dev/null
  until curl -s -m 10 "$U/status?t=$T" | grep -qE "DONE result|BUILD FAILED|SCENE CHECK FAILED"; do sleep 15; done
  curl -s -m 900 -o $D/result.tgz "$U/out?t=$T&n=result.tgz"; ls -la $D/result.tgz; curl -s -m 10 "$U/status?t=$T" > $D/pod_status.txt; cost;;
end) rp -X POST $API/pods/$ID/action -H 'content-type: application/json' -d '{"action":"terminate"}' > /dev/null 2>&1; rp -X DELETE $API/pods/$ID > /dev/null 2>&1; sleep 5
  cost; echo "pods now: $(rp $API/pods)"; echo "balance: $(rp $API/billing/balance)";;
esac
