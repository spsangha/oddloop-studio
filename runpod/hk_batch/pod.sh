#!/bin/bash
# HK Unlocked render library - runs ON the RunPod pod (or in the sandbox with DRYRUN=1).
# Env: DROP_TOKEN BRANCH MAXMIN (self-remove timer) RENDER_MIN (render window) PAR (parallel Blenders)
#      STILL_SPP LOOP_SPP NF ONLY (space-separated subject subset)
# Output (flat, served by recv.py at /out?n=): <subject>__<file>, plus contact_sheet.jpg, index.json.
# Status lines at /status. "READY <subject> <files...>" lines tell run.sh what to download.
# DRYRUN=1: same flow in the sandbox: W=<dir> DRY_REPO=<repo> DRY_BL=<blender binary>; CPU, tiny res, 2 frames,
#   2 subjects by default, `runpodctl remove` only printed.
DRYRUN=${DRYRUN:-0}; W=${W:-/workspace}; [ $DRYRUN = 1 ] && [ "$W" = /workspace ] && { echo "DRYRUN needs W=<sandbox dir>"; exit 2; }
export KW_W=$W; mkdir -p $W/out $W/r; cd $W
st(){ echo "$(date -u +%H:%M:%S) $*" >> $W/status.txt; }
rmpod(){ if [ $DRYRUN = 1 ]; then st "DRYRUN would run: runpodctl remove pod ${RUNPOD_POD_ID:-<id>} ($1)"; else runpodctl remove pod $RUNPOD_POD_ID; fi; }
T0=$(date +%s)
st "boot hk_batch dryrun=$DRYRUN"
TSEC=$(( ${MAXMIN:-40} * 60 )); [ $DRYRUN = 1 ] && TSEC=5   # dry run: fire early to prove the timer works (prints only)
( sleep $TSEC && { st "SELF-REMOVE timer fired"; rmpod timer; } ) &
B=blender-4.2.3-linux-x64
if [ $DRYRUN = 1 ]; then
  ln -sfn ${DRY_REPO:?} repo; ln -sfn $(dirname ${DRY_BL:?}) $B; cp repo/runpod/recv.py recv.py
  GPU=0; PCT=${PCT:-6}; STILL_SPP=${STILL_SPP:-2}; LOOP_SPP=${LOOP_SPP:-1}; LOOP_FRAMES=2; PAR=${PAR:-1}
  ONLY=${ONLY:-"tram_street dim_sum"}; export HKB_DATA=$W/data
else
  curl -fsSL "https://raw.githubusercontent.com/spsangha/oddloop-studio/${BRANCH}/runpod/recv.py" -o recv.py
  GPU=1; PCT=100; STILL_SPP=${STILL_SPP:-160}; LOOP_SPP=${LOOP_SPP:-28}; LOOP_FRAMES=${NF:-96}; PAR=${PAR:-3}
  export HKB_DATA=$W/data
fi
(python3 recv.py > recv.log 2>&1 & echo $! > recv.pid)
st "drop server up"
if [ $DRYRUN != 1 ]; then
  ( apt-get update -qq && apt-get install -y -qq --no-install-recommends libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libxkbcommon0 libsm6 xz-utils ffmpeg ) > apt.log 2>&1 & P1=$!
  ( curl -fsSL --retry 3 -o b.tar.xz https://download.blender.org/release/Blender4.2/$B.tar.xz && tar xf b.tar.xz && rm b.tar.xz ) & P2=$!
  git clone -q --depth 1 --filter=blob:none --sparse --branch "$BRANCH" https://github.com/spsangha/oddloop-studio.git repo \
    && git -C repo sparse-checkout set runpod hk/third_party/fonts/jf-openhuninn hk/third_party/data/hk-trails-gpx \
    && st "repo ok $(git -C repo rev-parse --short HEAD)"
  ( python3 repo/runpod/hk_batch/fetch.py > fetch.log 2>&1; st "fetch: $(tr '\n' ';' < data/fetch_log.txt)" ) & P3=$!
  wait $P1 $P2; st "blender+ffmpeg ok"
  ./$B/blender -b --factory-startup --python-expr "import bpy;p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.get_devices();print('GPUS', len([d for d in p.devices if d.type=='OPTIX']))" 2>&1 | grep -q "GPUS [1-9]" || { st "NO GPU - stopping"; rmpod nogpu; exit 1; }
  nvidia-smi --query-gpu=name,memory.total --format=csv,noheader >> status.txt
  wait $P3
else
  mkdir -p data; cp -n ${DRY_DATA:-/dev/null}/* data/ 2>/dev/null; [ -n "$(ls data)" ] || DRYRUN=1 python3 repo/runpod/hk_batch/fetch.py > fetch.log 2>&1
  st "fetch (dry): $(tr '\n' ';' < data/fetch_log.txt 2>/dev/null)"
fi
SUBJ=${ONLY:-$(python3 repo/runpod/hk_batch/order.py)}
# OptiX kernel warm-up: tiny frame of a real scene (first OptiX load ~5 min on a fresh pod)
T1=$(date +%s)
GPU=$GPU PCT=5 STILL_SPP=1 STILL_ONLY=1 LOOP_ONLY=0 NF=4 ./$B/blender -b --factory-startup --python repo/runpod/hk_batch/render.py -- tram_street $W/warm > warm.log 2>&1
st "warm-up $(( $(date +%s) - T1 ))s"
# render window: everything must finish by T_END (loops abort early and keep the still)
T_END=$(( T0 + ${RENDER_MIN:-30} * 60 )); [ $DRYRUN = 1 ] && T_END=$(( $(date +%s) + 3000 ))
echo $SUBJ | tr ' ' '\n' > queue.txt; : > done.txt
one(){  # render + encode + publish one subject
  s=$1; T1=$(date +%s)
  GPU=$GPU PCT=$PCT STILL_SPP=$STILL_SPP LOOP_SPP=$LOOP_SPP LOOP_FRAMES=$LOOP_FRAMES LOOP_ONLY=${LOOP_ONLY:-0} DEADLINE=$T_END \
    timeout 1500 ./$B/blender -b --factory-startup --python repo/runpod/hk_batch/render.py -- $s $W/r > r/$s.log 2>&1
  d=r/$s; [ -f $d/still.png ] || [ "${LOOP_ONLY:-0}" = 1 -a -f $d/meta.json ] || { st "FAILED $s $(grep -m1 -A3 Traceback r/$s.log | tr '\n' ' ' | cut -c1-300)"; return; }
  n=$(ls $d/frames 2>/dev/null | wc -l)
  if python3 -c "import json,sys;sys.exit(0 if json.load(open('$d/meta.json'))['loop'].get('complete') else 1)" 2>/dev/null; then
    ffmpeg -loglevel error -y -framerate 24 -i $d/frames/%04d.png -vf 'scale=trunc(iw/2)*2:trunc(ih/2)*2' -c:v libx264 -preset slow -crf 19 -pix_fmt yuv420p -movflags +faststart $d/loop.mp4
  fi
  TH=$d/still.png; [ -f $TH ] || TH=$d/frames/0001.png
  ffmpeg -loglevel error -y -i $TH -vf scale=270:-2 -q:v 3 $d/thumb.jpg
  rm -rf $d/frames
  cp repo/runpod/hk_batch/LICENCES.md $d/LICENCES.md 2>/dev/null
  F=""; for f in $(ls $d); do mv $d/$f out/${s}__$f; F="$F ${s}__$f"; done
  echo $s >> done.txt
  st "READY $s ($(( $(date +%s) - T1 ))s, $n frames)$F"
}
worker(){
  while true; do
    s=$( (flock 9; s=$(head -1 queue.txt); [ -n "$s" ] && sed -i 1d queue.txt; echo $s) 9>queue.lock )
    [ -z "$s" ] && return
    if [ $(date +%s) -gt $(( T_END - 120 )) ]; then st "LEFT $s (time)"; continue; fi
    one $s
  done
}
WP=""; for i in $(seq 1 $PAR); do worker & WP="$WP $!"; sleep 20; done
wait $WP     # only the workers (never a bare wait: the self-remove timer is a child too)
# contact sheet (in priority order) + index
L=""; N=0; for s in $SUBJ; do [ -f out/${s}__thumb.jpg ] && { L="$L -i out/${s}__thumb.jpg"; N=$((N+1)); }; done
if [ $N -gt 0 ]; then
  C=7; [ $N -lt 7 ] && C=$N; R=$(( (N + C - 1) / C ))
  ffmpeg -loglevel error -y $L -filter_complex "$(for i in $(seq 0 $((N-1))); do printf "[$i:v]scale=270:480,setsar=1[v$i];"; done)$(for i in $(seq 0 $((N-1))); do printf "[v$i]"; done)xstack=inputs=$N:layout=$(python3 -c "
n,c=$N,$C;print('|'.join('%d_%d'%((i%c)*270,(i//c)*480) for i in range(n)))"):fill=white" -frames:v 1 -q:v 3 out/contact_sheet.jpg 2>>status.txt \
    || ffmpeg -loglevel error -y $L -filter_complex "hstack=inputs=$N" out/contact_sheet.jpg
fi
python3 - <<P
import json, glob, os
idx = {}
for m in sorted(glob.glob('out/*__meta.json')):
    s = os.path.basename(m).split('__')[0]; d = json.load(open(m))
    idx[s] = {k: d.get(k) for k in ('title', 'data', 'res', 'loop', 'time_still_s')}
    idx[s]['files'] = sorted(os.path.basename(f) for f in glob.glob('out/%s__*' % s))
json.dump({'order': "$SUBJ".split(), 'done': idx, 'left': [s for s in "$SUBJ".split() if s not in idx]}, open('out/index.json', 'w'), indent=1)
P
st "DONE $(wc -l < done.txt) subjects, left: $(cat queue.txt | tr '\n' ' ') sheet=$( [ -f out/contact_sheet.jpg ] && echo yes || echo no) total=$(( $(date +%s) - T0 ))s"
[ $DRYRUN = 1 ] && { st "DRYRUN: pod would now idle until run.sh downloads and terminates it"; exit 0; }
sleep infinity
