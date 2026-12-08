#!/bin/bash
# Runs inside a RunPod GPU pod. Env: DROP_TOKEN, EP (e.g. ep_massagescurvy), SAMPLES, KW_REAL, OUT, BRANCH, MUSIC
W=/workspace; mkdir -p $W/out; cd $W
st(){ echo "$(date -u +%H:%M:%S) $*" >> $W/status.txt; }
st boot
curl -fsSL "https://raw.githubusercontent.com/spsangha/oddloop-studio/${BRANCH}/runpod/recv.py" -o recv.py && (python3 recv.py > recv.log 2>&1 &)
st "drop server up"
B=blender-4.2.3-linux-x64
( apt-get update -qq && apt-get install -y -qq --no-install-recommends libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libxkbcommon0 libsm6 xz-utils unzip ) > apt.log 2>&1
curl -fsSL --retry 3 -o b.tar.xz https://download.blender.org/release/Blender4.2/$B.tar.xz && tar xf b.tar.xz && rm b.tar.xz
st "blender ok $(ls -d $B)"
curl -fsSL --retry 4 -o mpfb.zip https://extensions.blender.org/download/sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/add-on-mpfb-v2.0.18.zip
curl -fsSL --retry 4 -o mh.zip https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip
./$B/blender -b --command extension install-file -r user_default -e mpfb.zip > mpfb.log 2>&1
D="$HOME/.config/blender/4.2/extensions/.user/user_default/mpfb/data"; mkdir -p "$D"; unzip -q -o mh.zip -d "$D"
st "mpfb ok skins=$(ls $D/skins | wc -l)"
git clone -q --depth 1 --branch "$BRANCH" https://github.com/spsangha/oddloop-studio.git repo
st "repo ok"
while [ ! -f drop/kwa.tgz.done ]; do sleep 5; done
mkdir -p kwa && tar xzf drop/kwa.tgz -C kwa && rm drop/kwa.tgz
st "cast ok files=$(ls kwa/humgen/cast | wc -l)"
export KW_HEADS=humgen KW_HG_LIB=$W/kwa/humgen/cast KW_HG_TEX=$W/kwa/humgen/tex KW_HG_DRAPE=$W/kwa/humgen/drape KW_GPU=1 ZK_TEX=$W/repo/assets/tex PCT=100
cd repo; EPF=loop/kw/$EP.py
python3 -m pip install -q fonttools shapely numpy pillow imageio-ffmpeg edge-tts > ../pip.log 2>&1
../$B/blender -b -P $EPF -- --cues cues.json > ../cues.log 2>&1
N=$(python3 -c "import json;c=json.load(open('cues.json'));print(round(c['duration']*c['fps']))")
st "cues ok frames=$N samples=$SAMPLES"
# fail fast: a host whose GPU cannot init would silently render on CPU (8 Dec: cuInit Unknown error -> 4 min/frame)
../$B/blender -b --python-expr "import bpy;p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='CUDA';p.get_devices();print('GPUS', len([d for d in p.devices if d.type=='CUDA']))" 2>&1 | grep -q "GPUS [1-9]" || { st "NO GPU - stopping"; runpodctl remove pod $RUNPOD_POD_ID; exit 1; }
T0=$(date +%s); mkdir -p frames; K=${PAR:-6}; TH=${TH:-3}  # 8 Dec: without -t each copy grabs every host core -> 80% idle from thread contention
# per-frame scene setup is CPU-bound (~25 s) while the GPU renders 128 samples in ~3 s, so run K Blender processes side by side
G=${RUNPOD_GPU_COUNT:-1}
for i in $(seq 0 $((K-1))); do a=$((N*i/K)); b=$((N*(i+1)/K)); CUDA_VISIBLE_DEVICES=$((i % G)) ../$B/blender -b -t $TH -P $EPF -- frames $a $b > ../r$i.log 2>&1 & done
st "parallel x$K started"
while [ $(ls frames | wc -l) -lt $N ]; do sleep 30; st "frames $(ls frames | wc -l)/$N in $(( $(date +%s) - T0 ))s"; pgrep -f "blender -b -P" > /dev/null || { st "blenders exited early"; break; }; done
wait
st "render done $(ls frames | wc -l)/$N in $(( $(date +%s) - T0 ))s"
FF=$(python3 -c 'import imageio_ffmpeg as f; print(f.get_ffmpeg_exe())'); mkdir -p $HOME/bin; ln -sf $FF $HOME/bin/ffmpeg; export PATH=$HOME/bin:$PATH
python3 loop/kw/post_kw.py frames cues.json assets/music/${MUSIC:-sneaky_snitch.mp3} "$OUT" > ../post.log 2>&1
cp "$OUT"* $W/out/ 2>/dev/null
st "DONE $(ls $W/out)"
# auto-stop: 45 min to collect the video, then the pod deletes itself
sleep 2700; st "auto-terminate"; runpodctl remove pod $RUNPOD_POD_ID; sleep infinity
