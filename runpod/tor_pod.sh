#!/bin/bash
# Odd Atlas tornado: render missing shard frame ranges on ONE RunPod GPU pod, encode seg_XX.mp4 like the GitHub workflow.
# Env: DROP_TOKEN, JOBS (e.g. 3,5,10,11,12), NW (parallel Blender copies), TH (threads each), SAMPLES, MAXMIN (runaway guard)
# DRYRUN=1: same script in the sandbox (W=<dir>, DRY_BL=<blender binary>), CPU, 1 frame per shard, tiny size; remove only printed.
DRYRUN=${DRYRUN:-0}; W=${W:-/workspace}; [ $DRYRUN = 1 ] && [ "$W" = /workspace ] && { echo "DRYRUN needs W"; exit 2; }
export KW_W=$W; mkdir -p $W/out $W/frames; cd $W
st(){ echo "$(date -u +%H:%M:%S) $*" >> $W/status.txt; }
rmpod(){ if [ $DRYRUN = 1 ]; then st "DRYRUN would run: runpodctl remove pod ${RUNPOD_POD_ID:-<id>} ($1)"; else runpodctl remove pod $RUNPOD_POD_ID; fi; }
st "boot tornado jobs=$JOBS nw=$NW th=$TH samples=$SAMPLES dryrun=$DRYRUN"
TSEC=$(( ${MAXMIN:-60} * 60 )); [ $DRYRUN = 1 ] && TSEC=3
( sleep $TSEC && { st "SELF-REMOVE timer fired"; rmpod timer; } ) &
B=blender-4.2.3-linux-x64
if [ $DRYRUN = 1 ]; then cp ${DRY_RECV:?} recv.py; BL=${DRY_BL:?}
else curl -fsSL "https://raw.githubusercontent.com/spsangha/oddloop-studio/runpod-gpu/runpod/recv.py" -o recv.py; BL=$W/$B/blender; fi
(python3 recv.py > recv.log 2>&1 & echo $! > recv.pid)
st "drop server up"
if [ $DRYRUN != 1 ]; then
  ( apt-get update -qq && apt-get install -y -qq --no-install-recommends libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libxkbcommon0 libsm6 xz-utils ) > apt.log 2>&1 & P1=$!
  ( curl -fsSL --retry 3 -o b.tar.xz https://download.blender.org/release/Blender4.2/$B.tar.xz && tar xf b.tar.xz && rm b.tar.xz ) & P2=$!
  ( python3 -m pip install -q imageio-ffmpeg ) > pip.log 2>&1 & P3=$!
  wait $P1 $P2 $P3; st "blender ok $(ls -d $B)"
  $BL -b --python-expr "import bpy;p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.get_devices();print('GPUS', len([d for d in p.devices if d.type=='OPTIX']))" 2>&1 | grep -q "GPUS [1-9]" || { st "NO GPU - stopping"; rmpod nogpu; exit 1; }
  nvidia-smi --query-gpu=name,memory.total --format=csv,noheader >> status.txt
  # warm OptiX kernels once before the parallel copies
  T1=$(date +%s); $BL -b --factory-startup --python-expr "
import bpy
sc=bpy.context.scene; sc.render.engine='CYCLES'; p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX'; p.get_devices()
for d in p.devices: d.use=True
sc.cycles.device='GPU'; sc.cycles.samples=1; sc.render.resolution_percentage=5
sc.render.filepath='$W/warm.png'; bpy.ops.render.render(write_still=True)" > warm.log 2>&1 &
  WUP=$!
else st "DRYRUN: GPU check skipped, CPU render"; WUP=""; fi
st "cpus $(nproc) ram $(free -g | awk '/Mem/{print $2}')G"
while [ ! -f drop/pack.tgz.done ]; do sleep 2; done
tar xzf drop/pack.tgz -C $W && rm drop/pack.tgz; st "pack ok $(ls tor_assets | wc -l) asset files"
if [ $DRYRUN != 1 ]; then
  python3 - <<'P'
s = open('tor.py').read()
o = "cy.device = 'CPU';"
n = ("p_ = bpy.context.preferences.addons['cycles'].preferences; p_.compute_device_type = 'OPTIX'; p_.get_devices()\n"
     "for d_ in p_.devices: d_.use = (d_.type == 'OPTIX')\ncy.device = 'GPU';")
assert o in s; open('tor.py', 'w').write(s.replace(o, n, 1))
P
  st "tor.py set to OptiX GPU"
fi
[ -n "$WUP" ] && { wait $WUP; st "warm-up $(( $(date +%s) - T1 ))s $(ls warm.png 2>/dev/null)"; }
N=3478; SH=20
python3 - "$JOBS" $N $SH $NW $DRYRUN <<'P' > lists.txt
import sys
jobs, N, SH, NW, dry = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5] == '1'
fr = []
for s in [int(x) for x in jobs.split(',')]:
    r = list(range(N * s // SH, N * (s + 1) // SH)); fr += r[:1] if dry else r
k = (len(fr) + NW - 1) // NW
for i in range(NW):
    c = fr[i * k:(i + 1) * k]
    if c: print(','.join(map(str, c)))
P
TOT=$(tr ',' '\n' < lists.txt | grep -c .); st "frames to render $TOT in $(wc -l < lists.txt) copies"
PCT=100; [ $DRYRUN = 1 ] && PCT=10 && SAMPLES=1
T2=$(date +%s); PIDS=""; i=0
while read -r L; do
  ( TOR_ASSETS=$W/tor_assets PCT=$PCT SAMPLES=$SAMPLES $BL -b -t $TH -P tor.py -- stills $L > w$i.log 2>&1; echo "exit $?" >> w$i.log ) & PIDS="$PIDS $!"; i=$((i+1))
done < lists.txt
( while :; do sleep 60; st "progress $(ls frames | wc -l)/$TOT after $(( $(date +%s) - T2 ))s"; done ) & PROG=$!
wait $PIDS; kill $PROG 2>/dev/null
st "render done $(ls frames | wc -l)/$TOT in $(( $(date +%s) - T2 ))s; errors: $(grep -l -E 'Traceback|exit [1-9]' w*.log | tr '\n' ' ')"
if [ $DRYRUN = 1 ]; then FF=ffmpeg; else FF=$(python3 -c 'import imageio_ffmpeg as f; print(f.get_ffmpeg_exe())'); fi
for s in ${JOBS//,/ }; do
  I0=$(( N * s / SH )); I1=$(( N * (s + 1) / SH )); C=$(( I1 - I0 )); [ $DRYRUN = 1 ] && C=1
  $FF -v error -y -framerate 30 -start_number $I0 -i frames/f_%05d.png -frames:v $C -c:v libx264 -preset medium -crf 12 -pix_fmt yuv420p out/seg_$(printf %02d $s).mp4 \
    && st "seg $s ok $(du -h out/seg_$(printf %02d $s).mp4 | cut -f1)" || st "seg $s FAILED"
done
st "DONE $(ls out | tr '\n' ' ')"
if [ $DRYRUN = 1 ]; then st "DRYRUN: would sleep 1200 then: runpodctl remove pod (auto-terminate)"; exit 0; fi
sleep 1200 && { st "auto-terminate"; rmpod auto; }; sleep infinity
