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
# ---- BEN STUDIO TEST (9 Dec 2026): same 9 cast-sheet shots of Ben, NOW (128 samples) vs STUDIO (KW_STUDIO=1, 512 samples)
cd repo; EPF=loop/kw/ep_castsheet.py; export KW_NOCHECK=1
../$B/blender -b --python-expr "import bpy;p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='CUDA';p.get_devices();print('GPUS', len([d for d in p.devices if d.type=='CUDA']))" 2>&1 | grep -q "GPUS [1-9]" || { st "NO GPU - stopping"; runpodctl remove pod $RUNPOD_POD_ID; exit 1; }
FR=${FRAMES:-27,81,99,117,153,207,225,261,279}; T0=$(date +%s); mkdir -p $W/now $W/studio
IFS=, read -ra A <<< "$FR"; n=${#A[@]}; G=3
for mode in now studio; do for g in $(seq 0 $((G-1))); do
  L=$(for i in $(seq $g $G $((n-1))); do printf '%s,' ${A[$i]}; done); L=${L%,}
  if [ $mode = studio ]; then SS=${STUDIO_SAMPLES:-512}; KS=1; else SS=128; KS=0; fi
  ONLY=$L SAMPLES=$SS KW_STUDIO=$KS ../$B/blender -b -t ${TH:-8} -P $EPF -- $W/$mode 0 1 > ../$mode$g.log 2>&1 &
done; done
st "ben studio x6 started frames=$FR"
wait
st "renders done now=$(ls $W/now | wc -l) studio=$(ls $W/studio | wc -l) in $(( $(date +%s) - T0 ))s"
grep -h "humgen studio" ../studio*.log | head -2 >> $W/status.txt
cd $W && tar czf out/ben_studio.tgz now studio *.log 2>/dev/null; st "DONE ben_studio.tgz $(du -h out/ben_studio.tgz | cut -f1)"
sleep 1800; st "auto-terminate"; runpodctl remove pod $RUNPOD_POD_ID; sleep infinity
