#!/bin/bash
# Runs inside ONE RunPod GPU pod. Env: DROP_TOKEN, BRANCH, CHAR, SRC, STAGE, OUTB, MAXMIN, TH, NW, SAMPLES
# DRYRUN=1 (owner rule 9 Dec 22:23): the SAME script, free, in the sandbox: W=/tmp/..., local repo (DRY_REPO),
#   local Blender (DRY_BL), CPU, 1 view, 8 samples, tiny res; drop server, upload, status, download and the
#   self-remove timer all run, but every `runpodctl remove` is only printed to status.txt.
DRYRUN=${DRYRUN:-0}; W=${W:-/workspace}; [ $DRYRUN = 1 ] && [ "$W" = /workspace ] && { echo "DRYRUN needs W=<sandbox dir>"; exit 2; }
export KW_W=$W; mkdir -p $W/out; cd $W
st(){ echo "$(date -u +%H:%M:%S) $*" >> $W/status.txt; }
rmpod(){ if [ $DRYRUN = 1 ]; then st "DRYRUN would run: runpodctl remove pod ${RUNPOD_POD_ID:-<id>} ($1)"; else runpodctl remove pod $RUNPOD_POD_ID; fi; }
st "boot $CHAR $STAGE from $SRC dryrun=$DRYRUN"
# runaway guard only; `&&` so killing the sleep can never remove the pod early. DRYRUN: 3 s, printed only.
TSEC=$(( ${MAXMIN:-40} * 60 )); [ $DRYRUN = 1 ] && TSEC=3
( sleep $TSEC && { st "SELF-REMOVE timer fired"; rmpod timer; } ) &
B=blender-4.2.3-linux-x64
if [ $DRYRUN = 1 ]; then
  ln -sfn ${DRY_REPO:?} repo; ln -sfn $(dirname ${DRY_BL:?}) $B; cp repo/runpod/recv.py recv.py
  st "repo ok (local $(git -C repo rev-parse --short HEAD)+worktree)"
  ln -sfn ${DRY_TEX:?} ph; st "poly haven ok (local) $(ls ph/ | wc -l) files"; st "blender ok $(ls -d $B)"
else
  curl -fsSL "https://raw.githubusercontent.com/spsangha/oddloop-studio/${BRANCH}/runpod/recv.py" -o recv.py
fi
(python3 recv.py > recv.log 2>&1 & echo $! > recv.pid)
st "drop server up"
if [ $DRYRUN != 1 ]; then
( apt-get update -qq && apt-get install -y -qq --no-install-recommends libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libxkbcommon0 libsm6 xz-utils ) > apt.log 2>&1 & P1=$!
( curl -fsSL --retry 3 -o b.tar.xz https://download.blender.org/release/Blender4.2/$B.tar.xz && tar xf b.tar.xz && rm b.tar.xz ) & P2=$!
git clone -q --depth 1 --branch "$BRANCH" https://github.com/spsangha/oddloop-studio.git repo && st "repo ok $(git -C repo rev-parse --short HEAD)"
mkdir -p ph && bash repo/runpod/ben_assets.sh $W/ph 2k 4k > ph.log 2>&1 && st "poly haven ok $(ls ph | wc -l) files"
wait $P1 $P2; st "blender ok $(ls -d $B)"
./$B/blender -b --python-expr "import bpy;p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.get_devices();print('GPUS', len([d for d in p.devices if d.type=='OPTIX']))" 2>&1 | grep -q "GPUS [1-9]" || { st "NO GPU - stopping"; rmpod nogpu; exit 1; }
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader >> status.txt
else st "DRYRUN: GPU check skipped, CPU render"; fi
st "cpus $(nproc) ram $(free -g | awk '/Mem/{print $2}')G"
# warm the OptiX kernels DURING the upload (factory scene with hair curves; kernels are cached for the real scene)
if [ "${SESSION:-0}" = 1 ]; then ( T1=$(date +%s); ./$B/blender -b --factory-startup --python-expr "
import bpy
sc=bpy.context.scene; sc.render.engine='CYCLES'; p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='NONE' if '$DRYRUN'=='1' else 'OPTIX'; p.get_devices()
for d in p.devices: d.use=True
sc.cycles.device='CPU' if '$DRYRUN'=='1' else 'GPU'; sc.cycles.samples=1; sc.render.resolution_percentage=5
o=bpy.data.objects['Cube']; o.modifiers.new('h','PARTICLE_SYSTEM'); ps=o.particle_systems[0].settings; ps.type='HAIR'; ps.count=200
sc.render.filepath='$W/warm_factory.png'; bpy.ops.render.render(write_still=True)" > warm_factory.log 2>&1; st "gpu warm-up (during upload) $(( $(date +%s) - T1 ))s $(ls warm_factory.png 2>/dev/null || grep -E "Error|rror:" warm_factory.log | head -2 | tr "\n" " ")" ) & WUP=$!; fi
while [ ! -f drop/kwa.tgz.done ]; do sleep 2; done
mkdir -p kwa && tar xzf drop/kwa.tgz -C kwa && rm drop/kwa.tgz
if [ $DRYRUN = 1 ]; then for d in tex drape; do [ -e kwa/humgen/$d ] || ln -s ${DRY_KA:?}/$d kwa/humgen/$d; done; else cp -n ph/* kwa/humgen/tex/; fi
st "cast ok $(ls kwa/humgen/cast | tr '\n' ' ')"
if [ "${SESSION:-0}" = 1 ]; then wait $WUP; st "SESSION ready (tune: bash repo/runpod/char_tune.sh <tag> '<K=V ...>'; finals: source repo/runpod/char_finish_render.sh)"
  [ $DRYRUN = 1 ] && { TSAMPLES=1 TPCT=4 TVIEWS=06_face bash repo/runpod/char_tune.sh dry "BF_HAIRX=1 BF_CLN=0.6 BF_KINK=0.004 BF_TONE=0.55" && st "DRYRUN session: tune ok, would wait for exec" || st "DRYRUN session: tune FAILED"; exit 0; }
  while [ ! -f $W/end_session ]; do sleep 5; done; st "session end requested"; sleep infinity; fi
source repo/runpod/char_finish_render.sh
if [ $DRYRUN = 1 ]; then st "DRYRUN: would sleep 1200 then: runpodctl remove pod (auto-terminate)"; exit 0; fi
sleep 1200; st "auto-terminate"; rmpod auto; sleep infinity
