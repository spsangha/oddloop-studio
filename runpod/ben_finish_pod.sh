#!/bin/bash
# Runs inside ONE RunPod GPU pod (Ben finish v2, 9 Dec 2026). Env: DROP_TOKEN, BRANCH, MAXMIN (self-remove), TH, SAMPLES
# Build Ben ONCE -> /workspace/ben_scene.blend, then render the 18 views from that one file with a small job queue
# (2 Blender copies, a 3rd/4th added only if the GPU is under-used and VRAM/RAM stay < ~85 %).
W=/workspace; mkdir -p $W/out $W/r; cd $W
st(){ echo "$(date -u +%H:%M:%S) $*" >> $W/status.txt; }
st boot
# safety timer: `&&` so killing the sleep can never remove the pod early (9 Dec: pkill of the sleep removed the pod)
( sleep $(( ${MAXMIN:-75} * 60 )) && { st "SELF-REMOVE timer"; runpodctl remove pod $RUNPOD_POD_ID; } ) &
curl -fsSL "https://raw.githubusercontent.com/spsangha/oddloop-studio/${BRANCH}/runpod/recv.py" -o recv.py && (python3 recv.py > recv.log 2>&1 &)
st "drop server up"
B=blender-4.2.3-linux-x64
( apt-get update -qq && apt-get install -y -qq --no-install-recommends libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libxkbcommon0 libsm6 xz-utils ) > apt.log 2>&1 & P1=$!
( curl -fsSL --retry 3 -o b.tar.xz https://download.blender.org/release/Blender4.2/$B.tar.xz && tar xf b.tar.xz && rm b.tar.xz ) & P2=$!
git clone -q --depth 1 --branch "$BRANCH" https://github.com/spsangha/oddloop-studio.git repo && st "repo ok"
mkdir -p ph && bash repo/runpod/ben_assets.sh $W/ph 2k 4k > ph.log 2>&1 && st "poly haven ok $(ls ph | wc -l) files"
wait $P1 $P2; st "blender ok $(ls -d $B)"
while [ ! -f drop/kwa.tgz.done ]; do sleep 3; done
mkdir -p kwa && tar xzf drop/kwa.tgz -C kwa && rm drop/kwa.tgz && cp -n ph/* kwa/humgen/tex/
st "cast ok $(ls kwa/humgen/cast | tr '\n' ' ')"
./$B/blender -b --python-expr "import bpy;p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.get_devices();print('GPUS', len([d for d in p.devices if d.type=='OPTIX']))" 2>&1 | grep -q "GPUS [1-9]" || { st "NO GPU - stopping"; runpodctl remove pod $RUNPOD_POD_ID; exit 1; }
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader >> status.txt; st "cpus $(nproc) ram $(free -g | awk '/Mem/{print $2}')G"
NW=${NW:-4} source repo/runpod/ben_finish_render.sh
sleep 1200; st "auto-terminate"; runpodctl remove pod $RUNPOD_POD_ID; sleep infinity
