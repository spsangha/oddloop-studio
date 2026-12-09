#!/bin/bash
# ONE RunPod pod: "pure HumGen" Ben vs our v3.1 vs best-HumGen-controls, same CC0 Poly Haven HDRI + AgX.
# Env: DROP_TOKEN BRANCH MAXMIN SAMPLES   Uploads: kwa.tgz (v3.1 cast blend + humgen/tex), urls.txt (HG packs,
#   short-lived links; never a token).  Builds with HumGen's API (hg_best.py), renders with hg_render.py, then idles
#   for approval until $W/end_session or the self-remove timer.
# DRYRUN=1: the SAME script in the sandbox (W=/tmp/..., DRY_REPO, DRY_BL, DRY_HGC content, DRY_HGS scripts dir,
#   DRY_HDRI): CPU, 1 sample, 5% res, every `runpodctl remove` only printed.
DRYRUN=${DRYRUN:-0}; W=${W:-/workspace}; [ $DRYRUN = 1 ] && [ "$W" = /workspace ] && { echo "DRYRUN needs W=<sandbox dir>"; exit 2; }
export KW_W=$W; mkdir -p $W/out $W/r; cd $W
st(){ echo "$(date -u +%H:%M:%S) $*" >> $W/status.txt; }
rmpod(){ if [ $DRYRUN = 1 ]; then st "DRYRUN would run: runpodctl remove pod ${RUNPOD_POD_ID:-<id>} ($1)"; else runpodctl remove pod $RUNPOD_POD_ID; fi; }
st "boot hg_best dryrun=$DRYRUN"
TSEC=$(( ${MAXMIN:-30} * 60 )); [ $DRYRUN = 1 ] && TSEC=3
( sleep $TSEC && { st "SELF-REMOVE timer fired"; rmpod timer; } ) &
B=blender-4.2.3-linux-x64; HDR=studio_small_09_2k.hdr
if [ $DRYRUN = 1 ]; then
  ln -sfn ${DRY_REPO:?} repo; ln -sfn $(dirname ${DRY_BL:?}) $B; cp repo/runpod/recv.py recv.py; mkdir -p ph; ln -sfn ${DRY_HDRI:?} ph/$HDR
  st "repo ok (local)"; GPU=0; SAMPLES=1; PCT=5
else
  curl -fsSL "https://raw.githubusercontent.com/spsangha/oddloop-studio/${BRANCH}/runpod/recv.py" -o recv.py; GPU=1; PCT=100
fi
(python3 recv.py > recv.log 2>&1 & echo $! > recv.pid)
st "drop server up"
if [ $DRYRUN != 1 ]; then
( apt-get update -qq && apt-get install -y -qq --no-install-recommends libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libxkbcommon0 libsm6 xz-utils ) > apt.log 2>&1 & P1=$!
( curl -fsSL --retry 3 -o b.tar.xz https://download.blender.org/release/Blender4.2/$B.tar.xz && tar xf b.tar.xz && rm b.tar.xz ) & P2=$!
git clone -q --depth 1 --branch "$BRANCH" https://github.com/spsangha/oddloop-studio.git repo && st "repo ok $(git -C repo rev-parse --short HEAD)"
mkdir -p ph && curl -fsSL --retry 3 -o ph/$HDR https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/$HDR && st "hdri ok $(du -h ph/$HDR | cut -f1)"
wait $P1 $P2; st "blender ok"
./$B/blender -b --python-expr "import bpy;p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.get_devices();print('GPUS', len([d for d in p.devices if d.type=='OPTIX']))" 2>&1 | grep -q "GPUS [1-9]" || { st "NO GPU - stopping"; rmpod nogpu; exit 1; }
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader >> status.txt
# OptiX kernel warm-up while the packs download
( T1=$(date +%s); ./$B/blender -b --factory-startup --python-expr "
import bpy
sc=bpy.context.scene; sc.render.engine='CYCLES'; p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX'; p.get_devices()
for d in p.devices: d.use=True
sc.cycles.device='GPU'; sc.cycles.samples=1; sc.render.resolution_percentage=5
o=bpy.data.objects['Cube']; o.modifiers.new('h','PARTICLE_SYSTEM'); ps=o.particle_systems[0].settings; ps.type='HAIR'; ps.count=200
sc.render.filepath='$W/warm.png'; bpy.ops.render.render(write_still=True)" > warm.log 2>&1; st "gpu warm-up $(( $(date +%s) - T1 ))s" ) & WUP=$!
fi
while [ ! -f drop/kwa.tgz.done ] || [ ! -f drop/urls.txt.done ]; do sleep 2; done
mkdir -p kwa && tar xzf drop/kwa.tgz -C kwa && rm drop/kwa.tgz; st "cast ok $(ls kwa/humgen/cast | tr '\n' ' ')"
if [ $DRYRUN = 1 ]; then mkdir -p hg; ln -sfn ${DRY_HGC:?} hg/content; ln -sfn ${DRY_HGS:?} hgs; st "HG packs (local) ok"
else
  mkdir -p hg/content hgs/addons; T1=$(date +%s)
  DLP=""; while read -r name url; do ( curl -fsSL --retry 3 -o "hg/$name" "$url" && st "got $name $(du -h "hg/$name" | cut -f1)" ) & DLP="$DLP $!"; done < drop/urls.txt
  wait $DLP    # only the downloads: a bare `wait` also waits for the warm-up and the 28-min self-remove timer (9 Dec bug)
  rm -f drop/urls.txt
  python3 - <<'P'
import zipfile, glob, os
for f in glob.glob('hg/*.hgpack'): zipfile.ZipFile(f).extractall('hg/content'); os.remove(f)
for f in glob.glob('hg/HumGen3D*.zip'): zipfile.ZipFile(f).extractall('hgs/addons'); os.remove(f)
P
  ls hgs/addons/HumGen3D/__init__.py > /dev/null && st "HG packs ok $(( $(date +%s) - T1 ))s, content $(du -sh hg/content | cut -f1)" || { st "HG INSTALL FAILED"; }
fi
export BLENDER_USER_SCRIPTS=$W/hgs HG_CONTENT=$W/hg/content KW_TEX=$W/kwa/humgen/tex
BLD(){ HGMODE=$2 HGSET="$4" HGOUT=$W/r/$1.blend timeout 1200 ./$B/blender -b $3 -P repo/runpod/hg_best.py > build_$1.log 2>&1 && [ -f r/$1.blend ] && st "built $1 $(grep -o '"missing_images": \[[^]]*\]' build_$1.log)" || st "BUILD FAILED $1"; }
BP=""; BLD pure pure "" "" & BP="$BP $!"; BLD best best "" "" & BP="$BP $!"; BLD best2 best "" '{"hair": "hair/head/male/Short/Short Combed.json"}' & BP="$BP $!"
BLD v31 v31 kwa/humgen/cast/m_young_caucasian_v3_1.blend "" & BP="$BP $!"; wait $BP
[ $DRYRUN != 1 ] && wait $WUP
REN(){ HDRI=$W/ph/$HDR RDIR=$W/r TAG=$1 SAMPLES=${SAMPLES:-512} PCT=$PCT GPU=$GPU EXPO=${EXPO:-0} timeout 2400 ./$B/blender -b r/$1.blend -P repo/runpod/hg_render.py > render_$1.log 2>&1; st "rendered $1 $(ls r/$1_*.png 2>/dev/null | wc -l) views"; }
T1=$(date +%s); for pair in "v31 pure" "best best2"; do RP=""; for m in $pair; do [ -f r/$m.blend ] && { REN $m & RP="$RP $!"; }; done; wait $RP; done   # 2 at a time (H100 lesson; sandbox RAM)
st "renders $(( $(date +%s) - T1 ))s"
tar czf out/result.tgz r/*.png r/*_settings.json build_*.log render_*.log status.txt r/pure.blend r/best.blend r/best2.blend 2>/dev/null
st "DONE result.tgz $(du -h out/result.tgz | cut -f1)"
[ $DRYRUN = 1 ] && { st "DRYRUN: would idle for approval until end_session / timer"; exit 0; }
while [ ! -f $W/end_session ]; do sleep 5; done; st "session end requested"; sleep infinity
