#!/bin/bash
# Live tuning ON THE POD (owner 10 Dec: "render direct on machine"). One call = one test set with the EXACT final light:
#   bash repo/runpod/char_tune.sh <tag> "BF_TONE=0.55 BF_HAIRX=1 ..."   (run with nohup; writes out/t_<tag>.tgz + status line)
# Views: 06_face (full face front), 20_face_34_2x (3/4 face), 01_front (full body), 15_hair; reduced samples, same res as finals.
W=${W:-/workspace}; cd $W; B=blender-4.2.3-linux-x64; TAG=$1; KV=$2
st(){ echo "$(date -u +%H:%M:%S) $*" >> $W/status.txt; }
export BF_CHAR=$CHAR BF_TEX=${DRY_PHTEX:-$W/kwa/humgen/tex} BF_RES=${BF_RES:-2k} BF_HRES=${BF_HRES:-4k} KW_HG_TEX=$W/kwa/humgen/tex KW_HG_DRAPE=$W/kwa/humgen/drape BF_KW=$W/repo/loop/kw
G=1; [ "${DRYRUN:-0}" = 1 ] && G=0
T0=$(date +%s); mkdir -p tune/$TAG; S=${TSAMPLES:-128}; P=${TPCT:-50}
env $KV BF_V3=1 BF_V3PATH=$W/tune/$TAG/char.blend BF_MODE=build BF_SCENE=$W/tune/$TAG/scene.blend ./$B/blender -b -t 32 $W/kwa/humgen/cast/$SRC.blend -P repo/runpod/ben_finish.py > tune/$TAG/build.log 2>&1
grep -q "BUILD ONLY DONE" tune/$TAG/build.log || { st "TUNE $TAG BUILD FAILED $(grep -E 'Error|Trace' tune/$TAG/build.log | head -2 | tr '\n' ' ')"; exit 1; }
for v in ${TVIEWS:-06_face 20_face_34_2x 01_front 15_hair}; do
  pc=$P; [[ $v == *_2x ]] && pc=$(( P / 2 ))   # 2x views double PCT internally: same pixels as 06_face
  ( env $KV BF_GPU=$G BF_SAMPLES=$S BF_PCT=$pc BF_VIEWS=$v BF_OUT=$W/tune/$TAG ./$B/blender -b -t 32 tune/$TAG/scene.blend -P repo/runpod/ben_finish.py > tune/$TAG/r_$v.log 2>&1 ) &
done; wait
echo "$KV" > tune/$TAG/settings.txt
tar czf out/t_$TAG.tgz -C tune/$TAG $(cd tune/$TAG && ls *.png settings.txt build.log) 2>/dev/null
st "TUNE $TAG done in $(( $(date +%s) - T0 ))s: $(ls tune/$TAG/*.png 2>/dev/null | wc -l) views [$KV]"
rm -f tune/$TAG/scene.blend
