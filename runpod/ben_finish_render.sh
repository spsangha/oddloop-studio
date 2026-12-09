#!/bin/bash
# build once + 18-view render queue (sourced by ben_finish_pod.sh; can be re-run alone on a live pod)
W=/workspace; cd $W; B=blender-4.2.3-linux-x64
st(){ echo "$(date -u +%H:%M:%S) $*" >> $W/status.txt; }
export BF_TEX=$W/kwa/humgen/tex BF_RES=2k BF_HRES=4k KW_HG_TEX=$W/kwa/humgen/tex KW_HG_DRAPE=$W/kwa/humgen/drape BF_KW=$W/repo/loop/kw
T0=$(date +%s)
# ---- build ONCE (also writes the v2 cast)
BF_MODE=build BF_SCENE=$W/ben_scene.blend BF_V2=$W/kwa/humgen/cast/m_young_caucasian_v2.blend \
  ./$B/blender -b -t ${TH:-8} kwa/humgen/cast/m_young_caucasian.blend -P repo/runpod/ben_finish.py > build.log 2>&1
grep -q "BUILD ONLY DONE" build.log || { st "BUILD FAILED $(tail -3 build.log | tr '\n' ' ')"; tar czf out/ben_finish.tgz *.log; st "DONE (failed build)"; exit 1; }
st "built once in $(( $(date +%s) - T0 ))s: $(grep -o 'saved scene.*' build.log)"
# ---- render queue: every worker loads the same ben_scene.blend and takes the next free view
VIEWS="06_face 08_hand_grip 15_hair 01_front 05_threequarter 10_smile 13_sitting 14_walking 18_indoor_full 02_back 03_left 04_right 07_hand_relaxed 09_clothes 11_talking 12_surprised 16_shoes 17_neck_collar"
mkdir -p lock
worker(){ for v in $VIEWS; do mkdir lock/$v 2>/dev/null || continue
    BF_GPU=1 BF_SAMPLES=${SAMPLES:-512} BF_PCT=100 BF_VIEWS=$v BF_OUT=$W/r ./$B/blender -b -t ${TH:-8} ben_scene.blend -P repo/runpod/ben_finish.py > w_$v.log 2>&1
    st "$v $(grep -o 'rendered.*' w_$v.log | tail -1)"; done; }
for k in $(seq 1 ${NW:-2}); do worker & WP="$WP $!"; done
N=${NW:-2}
for k in 1 2; do sleep 75
  U=$(nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv,noheader,nounits | head -1)
  R=$(free | awk '/Mem/{printf "%d", $3*100/$2}'); st "check $k: gpu util,used,total MiB = $U ; ram ${R}% ; workers $N"
  g=$(echo $U | cut -d, -f1 | tr -d ' '); mu=$(echo $U | cut -d, -f2 | tr -d ' '); mt=$(echo $U | cut -d, -f3 | tr -d ' ')
  if [ "$g" -lt 85 ] && [ $(( mu * 100 / mt )) -lt 55 ] && [ "$R" -lt 55 ]; then worker & WP="$WP $!"; N=$((N+1)); st "added worker -> $N"; fi
done
wait $WP
st "renders done $(ls r | wc -l) in $(( $(date +%s) - T0 ))s"
cd $W && tar czf out/ben_finish.tgz r kwa/humgen/cast/m_young_caucasian_v2.blend $(ls ph/*.jpg | grep -E 'cotton_jersey|denim|brown_leather') *.log status.txt 2>/dev/null
st "DONE ben_finish.tgz $(du -h out/ben_finish.tgz | cut -f1)"
