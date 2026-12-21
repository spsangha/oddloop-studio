#!/bin/bash
# Odd Atlas tornado long + Short A fix round: render frame ranges with Eevee on ONE RunPod GPU pod and encode
# seg_<a>_<b>.mp4 exactly like the GitHub workflow (x264 medium crf 13 yuv420p), so the GitHub finish can splice them.
# Env: DROP_TOKEN, JOBS="long:14930-15706,shorta:4064-4394" (end exclusive), NW (Blender copies per job), SAMPLES, MAXMIN
# DRYRUN=1: same script in the sandbox (W=<dir>, DRY_BL=<blender>, DRY_RECV=<recv.py>), 2 frames per job at 10 %, no GPU, no removal.
DRYRUN=${DRYRUN:-0}; W=${W:-/workspace}; [ $DRYRUN = 1 ] && [ "$W" = /workspace ] && { echo "DRYRUN needs W"; exit 2; }
export KW_W=$W; mkdir -p $W/out $W/frames; cd $W
st(){ echo "$(date -u +%H:%M:%S) $*" >> $W/status.txt; }
rmpod(){ if [ $DRYRUN = 1 ]; then st "DRYRUN would run: runpodctl remove pod ${RUNPOD_POD_ID:-<id>} ($1)"; else runpodctl remove pod $RUNPOD_POD_ID; fi; }
st "boot tl jobs=$JOBS nw=$NW samples=$SAMPLES dryrun=$DRYRUN"
TSEC=$(( ${MAXMIN:-60} * 60 )); [ $DRYRUN = 1 ] && TSEC=3
( sleep $TSEC && { st "SELF-REMOVE timer fired"; rmpod timer; } ) &
B=blender-4.2.3-linux-x64
if [ $DRYRUN = 1 ]; then cp ${DRY_RECV:?} recv.py; BL=${DRY_BL:?}
else curl -fsSL "https://raw.githubusercontent.com/spsangha/oddloop-studio/runpod-gpu/runpod/recv.py" -o recv.py; BL=$W/$B/blender; fi
(python3 recv.py > recv.log 2>&1 & echo $! > recv.pid)
st "drop server up"
if [ $DRYRUN != 1 ]; then
  ( apt-get update -qq && apt-get install -y -qq --no-install-recommends libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libegl1 libglvnd0 libxkbcommon0 libsm6 xz-utils ) > apt.log 2>&1 & P1=$!
  ( curl -fsSL --retry 3 -o b.tar.xz https://download.blender.org/release/Blender4.2/$B.tar.xz && tar xf b.tar.xz && rm b.tar.xz ) & P2=$!
  ( python3 -m pip install -q imageio-ffmpeg ) > pip.log 2>&1 & P3=$!
  wait $P1 $P2 $P3; st "blender ok $(ls -d $B)"
  nvidia-smi --query-gpu=name,memory.total --format=csv,noheader >> status.txt
  # Eevee must run on the NVIDIA GPU (not Mesa llvmpipe) or this pod is pointless
  $BL -b --factory-startup --python-expr "
import bpy, gpu
sc=bpy.context.scene; sc.render.engine='BLENDER_EEVEE_NEXT'; sc.render.resolution_percentage=10
sc.render.filepath='$W/warm.png'; bpy.ops.render.render(write_still=True)
print('GPUREN', gpu.platform.vendor_get(), '|', gpu.platform.renderer_get())" > warm.log 2>&1
  R=$(grep GPUREN warm.log); st "eevee: $R"
  echo "$R" | grep -qi nvidia || { st "NO GPU - stopping"; tail -5 warm.log >> status.txt; rmpod nogpu; exit 1; }
fi
st "cpus $(nproc) ram $(free -g | awk '/Mem/{print $2}')G"
while [ ! -f drop/pack.tgz.done ]; do sleep 2; done
tar xzf drop/pack.tgz -C $W && rm drop/pack.tgz; st "pack ok $(ls tor_assets | wc -l) asset files"
PCT=100; [ $DRYRUN = 1 ] && PCT=10 && SAMPLES=1
T2=$(date +%s); PIDS=""; TOT=0
for J in ${JOBS//,/ }; do
  P=${J%%:*}; R=${J#*:}; A=${R%-*}; E=${R#*-}; [ $DRYRUN = 1 ] && E=$(( A + 2 ))
  TOT=$(( TOT + E - A )); mkdir -p frames/$P
  for i in $(seq 0 $(( NW - 1 ))); do
    a=$(( A + (E - A) * i / NW )); b=$(( A + (E - A) * (i + 1) / NW )); [ $b -le $a ] && continue
    case $P in
      long)   ENVS="PROJ=long VO=$W/repo/vo_long"; S=$W/repo/long3d.py ;;
      shorta) ENVS="WARP=$W/repo/warp_a.json"; S=$W/repo/shorta/tora.py ;;
      shortb) ENVS="PROJ=long VO=$W/repo/vo_long ORIENT=portrait WARP=$W/repo/warp_b.json"; S=$W/repo/long3d.py ;;
    esac
    ( env $ENVS TOR_ASSETS=$W/tor_assets PCT=$PCT SAMPLES=$SAMPLES FRAMES=$W/frames/$P $BL -b -P $S -- frames $a $b > w_${P}_$i.log 2>&1; echo "exit $?" >> w_${P}_$i.log ) & PIDS="$PIDS $!"
  done
done
st "frames to render $TOT"
( while :; do sleep 60; st "progress $(find frames -name '*.png' | wc -l)/$TOT after $(( $(date +%s) - T2 ))s"; done ) & PROG=$!
wait $PIDS; kill $PROG 2>/dev/null
st "render done $(find frames -name '*.png' | wc -l)/$TOT in $(( $(date +%s) - T2 ))s; errors: $(grep -l -E 'Traceback|exit [1-9]' w_*.log | tr '\n' ' ')"
if [ $DRYRUN = 1 ]; then FF=ffmpeg; else FF=$(python3 -c 'import imageio_ffmpeg as f; print(f.get_ffmpeg_exe())'); fi
for J in ${JOBS//,/ }; do
  P=${J%%:*}; R=${J#*:}; A=${R%-*}; E=${R#*-}; [ $DRYRUN = 1 ] && E=$(( A + 2 ))
  O=out/${P}_seg_$(printf %05d $A)_$(printf %05d $E).mp4
  $FF -v error -y -framerate 30 -start_number $A -i frames/$P/f_%05d.png -frames:v $(( E - A )) -c:v libx264 -preset medium -crf 13 -pix_fmt yuv420p $O \
    && st "seg $O ok $(du -h $O | cut -f1)" || st "seg $O FAILED"
done
st "DONE $(ls out | tr '\n' ' ')"
if [ $DRYRUN = 1 ]; then st "DRYRUN: would sleep 1500 then: runpodctl remove pod (auto-terminate)"; exit 0; fi
sleep 1500 && { st "auto-terminate"; rmpod auto; }; sleep infinity
