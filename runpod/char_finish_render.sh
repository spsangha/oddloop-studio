#!/bin/bash
# Inside the pod: build the character ONCE, warm the GPU kernels once, then the 20-view render queue.
# Env: CHAR (slot stem), SRC (blend stem to start from), STAGE (v2|v3), OUTB (output blend stem), TH, NW, SAMPLES, VIEWS
W=${W:-/workspace}; cd $W; B=blender-4.2.3-linux-x64
G=1; PCT=100; [ "${DRYRUN:-0}" = 1 ] && { G=0; PCT=4; SAMPLES=8; NW=1; TH=2; VIEWS=01_front; }
st(){ echo "$(date -u +%H:%M:%S) $*" >> $W/status.txt; }
export BF_CHAR=$CHAR BF_TEX=${DRY_PHTEX:-$W/kwa/humgen/tex} BF_RES=${BF_RES:-2k} BF_HRES=${BF_HRES:-4k} KW_HG_TEX=$W/kwa/humgen/tex KW_HG_DRAPE=$W/kwa/humgen/drape BF_KW=$W/repo/loop/kw
CAST=$W/kwa/humgen/cast; T0=$(date +%s)
if [ "$STAGE" = v3 ]; then EXTRA="BF_V3=1 BF_V3PATH=$CAST/$OUTB.blend"; else EXTRA="BF_V2=$CAST/$OUTB.blend"; fi
env $EXTRA BF_MODE=build BF_SCENE=$W/scene.blend ./$B/blender -b -t ${TH:-16} $CAST/$SRC.blend -P repo/runpod/ben_finish.py > build.log 2>&1
grep -q "BUILD ONLY DONE" build.log || { st "BUILD FAILED $(grep -E 'Error|Trace' build.log | head -3 | tr '\n' ' ')"; tar czf out/result.tgz *.log status.txt; st "DONE (failed build)"; exit 1; }
st "built once in $(( $(date +%s) - T0 ))s: $(grep -o 'saved scene.*' build.log)"
# the saved scene must still hold every world + material (pod 1, 9 Dec: worlds dropped on save)
SC=$(./$B/blender -b scene.blend --python-expr "import bpy;print('SCENECHK worlds',len(bpy.data.worlds),'|'.join(sorted(w.name for w in bpy.data.worlds)),'mats',len(bpy.data.materials))" 2>/dev/null | grep SCENECHK)
st "$SC"; [ "$(echo $SC | awk '{print $3}')" -ge 2 ] 2>/dev/null || { st "SCENE CHECK FAILED (worlds)"; tar czf out/result.tgz *.log status.txt; st "DONE (failed scene check)"; exit 1; }
# one tiny GPU frame of the real scene so the OptiX kernels compile ONCE (9 Dec: 6 copies compiling at once = 5.5 min idle GPU)
T1=$(date +%s); BF_GPU=$G BF_SAMPLES=1 BF_PCT=4 BF_VIEWS=01_front BF_OUT=$W/warm ./$B/blender -b -t ${TH:-16} scene.blend -P repo/runpod/ben_finish.py > warm.log 2>&1
st "gpu warm-up $(( $(date +%s) - T1 ))s"
VIEWS=${VIEWS:-"19_face_front_2x 20_face_34_2x 06_face 15_hair 08_hand_grip 10_smile 11_talking 12_surprised 01_front 05_threequarter 13_sitting 14_walking 18_indoor_full 02_back 03_left 04_right 07_hand_relaxed 09_clothes 16_shoes 17_neck_collar"}
mkdir -p lock r
worker(){ for v in $VIEWS; do mkdir lock/$v 2>/dev/null || continue
    BF_GPU=$G BF_SAMPLES=${SAMPLES:-512} BF_PCT=$PCT BF_VIEWS=$v BF_OUT=$W/r ./$B/blender -b -t ${TH:-16} scene.blend -P repo/runpod/ben_finish.py > w_$v.log 2>&1
    st "$v $(grep -o 'rendered.*' w_$v.log | tail -1)"; done; }
WP=""; for k in $(seq 1 ${NW:-6}); do worker & WP="$WP $!"; done; N=${NW:-6}
[ $G = 1 ] && for k in 1 2; do sleep 60
  U=$(nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv,noheader,nounits | head -1)
  R=$(free | awk '/Mem/{printf "%d", $3*100/$2}'); st "check $k: gpu util,used,total MiB = $U ; ram ${R}% ; workers $N"
  g=$(echo $U | cut -d, -f1 | tr -d ' '); mu=$(echo $U | cut -d, -f2 | tr -d ' '); mt=$(echo $U | cut -d, -f3 | tr -d ' ')
  if [ "$g" -lt 85 ] && [ $(( mu * 100 / mt )) -lt 60 ] && [ "$R" -lt 60 ]; then worker & WP="$WP $!"; N=$((N+1)); st "added worker -> $N"; fi
done
wait $WP
st "renders done $(ls r | wc -l) in $(( $(date +%s) - T0 ))s"
BL_OUT=kwa/humgen/cast/$OUTB.blend; [ "${DRYRUN:-0}" = 1 ] && BL_OUT=""   # dry: keep the sandbox disk free
cd $W && tar czf out/result.tgz r $BL_OUT $(ls ph/*.jpg | grep -E 'cotton_jersey|denim|brown_leather') *.log status.txt 2>/dev/null
st "DONE result.tgz $(du -h out/result.tgz | cut -f1)"
