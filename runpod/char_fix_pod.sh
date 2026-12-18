#!/bin/bash
# Daily character fix (runpod/CHAR_DAILY_LOG.md) on ONE RunPod pod: build the character with HumGen's API (hg_cast.py,
# the 12 Dec cast method), apply the ONE HumGen-control fix (FIX script), render BEFORE and AFTER at the same light
# (char_fix_render.py: 6 views 1080x1920 + Lab skin view each), pack out/result.tgz for the sandbox to download.
# Env: DROP_TOKEN BRANCH MAXMIN SLUG FIX (runpod/<script>.py) SAMPLES SKIN_SAMPLES   Upload: urls.txt (5-min HG pack links)
# DRYRUN=1: the SAME script in the sandbox (W, DRY_REPO, DRY_BL, DRY_HGC, DRY_HGS, DRY_HDRI): CPU, 1 sample, 1 view,
#   4% res, every `runpodctl remove` only printed (timer 3 s).
DRYRUN=${DRYRUN:-0}; W=${W:-/workspace}; [ $DRYRUN = 1 ] && [ "$W" = /workspace ] && { echo "DRYRUN needs W=<sandbox dir>"; exit 2; }
SLUG=${SLUG:-named_Ben}; FIX=${FIX:-runpod/char_fix_brows.py}
export KW_W=$W; mkdir -p $W/out $W/r $W/b; cd $W
st(){ echo "$(date -u +%H:%M:%S) $*" >> $W/status.txt; }
rmpod(){ if [ $DRYRUN = 1 ]; then st "DRYRUN would run: runpodctl remove pod ${RUNPOD_POD_ID:-<id>} ($1)"; else runpodctl remove pod $RUNPOD_POD_ID; fi; }
st "boot char_fix slug=$SLUG fix=$FIX dryrun=$DRYRUN"
TSEC=$(( ${MAXMIN:-40} * 60 )); [ $DRYRUN = 1 ] && TSEC=3
sleep $TSEC && { st "SELF-REMOVE timer fired"; rmpod timer; } &       # never ( sleep; remove ): killing the sleep would remove at once (9 Dec)
TIMER=$!
B=blender-4.2.3-linux-x64; HDR=studio_small_09_2k.hdr
if [ $DRYRUN = 1 ]; then
  ln -sfn ${DRY_REPO:?} repo; ln -sfn $(dirname ${DRY_BL:?}) $B; cp repo/runpod/recv.py recv.py; mkdir -p ph; ln -sfn ${DRY_HDRI:?} ph/$HDR
  st "repo ok (local)"; GPU=0; PCT=4; SAMP=1; SKS=1; VIEWS=face_front
else
  curl -fsSL "https://raw.githubusercontent.com/spsangha/oddloop-studio/${BRANCH}/runpod/recv.py" -o recv.py; GPU=1; PCT=100
  SAMP=${SAMPLES:-512}; SKS=${SKIN_SAMPLES:-256}; VIEWS=face_front,face_34,body_front,body_34,hands,clothes
fi
(python3 recv.py > recv.log 2>&1 & echo $! > recv.pid)
st "drop server up"
if [ $DRYRUN != 1 ]; then
( apt-get update -qq && apt-get install -y -qq --no-install-recommends libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libxkbcommon0 libsm6 xz-utils ) > apt.log 2>&1 & P1=$!
( curl -fsSL --retry 3 -o b.tar.xz https://download.blender.org/release/Blender4.2/$B.tar.xz && tar xf b.tar.xz && rm b.tar.xz ) & P2=$!
git clone -q --depth 1 --branch "$BRANCH" https://github.com/spsangha/oddloop-studio.git repo && st "repo ok $(git -C repo rev-parse --short HEAD)"
mkdir -p ph; curl -fsSL --retry 3 -o ph/$HDR https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/$HDR && st "hdri ok"
wait $P1 $P2; st "blender ok"
./$B/blender -b --python-expr "import bpy;p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.get_devices();print('GPUS', len([d for d in p.devices if d.type=='OPTIX']))" 2>&1 | grep -q "GPUS [1-9]" || { st "NO GPU - stopping"; rmpod nogpu; exit 1; }
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader >> status.txt
( T1=$(date +%s); ./$B/blender -b --factory-startup --python-expr "
import bpy
sc=bpy.context.scene; sc.render.engine='CYCLES'; p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX'; p.get_devices()
for d in p.devices: d.use=True
sc.cycles.device='GPU'; sc.cycles.samples=1; sc.render.resolution_percentage=5
o=bpy.data.objects['Cube']; o.modifiers.new('h','PARTICLE_SYSTEM'); ps=o.particle_systems[0].settings; ps.type='HAIR'; ps.count=200
sc.render.filepath='$W/warm.png'; bpy.ops.render.render(write_still=True)" > warm.log 2>&1; st "gpu warm-up $(( $(date +%s) - T1 ))s" ) & WUP=$!
fi
while [ ! -f drop/urls.txt.done ]; do sleep 2; done
if [ $DRYRUN = 1 ]; then mkdir -p hg; ln -sfn ${DRY_HGC:?} hg/content; ln -sfn ${DRY_HGS:?} hgs; st "HG packs (local) ok"
else
  mkdir -p hg/content hgs/addons; T1=$(date +%s)
  DLP=""; while read -r name url; do ( curl -fsSL --retry 3 -o "hg/$name" "$url" && st "got $name $(du -h "hg/$name" | cut -f1)" || st "DOWNLOAD FAILED $name" ) & DLP="$DLP $!"; done < drop/urls.txt
  wait $DLP    # only the downloads (a bare wait also waits for the timer: 10 Dec bug)
  rm -f drop/urls.txt
  python3 - <<'P'
import zipfile, glob, os
for f in glob.glob('hg/*.hgpack'): zipfile.ZipFile(f).extractall('hg/content'); os.remove(f)
for f in glob.glob('hg/HumGen3D*.zip'): zipfile.ZipFile(f).extractall('hgs/addons'); os.remove(f)
P
  ls hgs/addons/HumGen3D/__init__.py > /dev/null && st "HG packs ok $(( $(date +%s) - T1 ))s, content $(du -sh hg/content | cut -f1)" || st "HG INSTALL FAILED"
fi
export BLENDER_USER_SCRIPTS=$W/hgs HG_CONTENT=$W/hg/content
T1=$(date +%s)
SLUG=$SLUG OUTD=$W/b HG_NOVAR=1 timeout 900 ./$B/blender -b -P repo/runpod/hg_cast.py > b/build.log 2>&1 < /dev/null
[ -f b/$SLUG.blend ] && st "BUILT $SLUG $(( $(date +%s) - T1 ))s $(grep -o 'checks_pass": [a-z]*' b/${SLUG}_settings.json)" || { st "BUILD_FAILED $(tail -c 300 b/build.log | tr '\n' ' ')"; }
OUT=$W/b/${SLUG}_fix.blend LOGJ=$W/r/fix.json timeout 600 ./$B/blender -b b/$SLUG.blend -P repo/$FIX > b/fix.log 2>&1 < /dev/null
[ -f b/${SLUG}_fix.blend ] && st "FIXED $(grep -o '^BROWFIX.*\|^HGFIX.*' b/fix.log | head -c 300)" || st "FIX_FAILED $(tail -c 300 b/fix.log | tr '\n' ' ')"
[ $DRYRUN != 1 ] && wait $WUP
if [ -f b/${SLUG}_fix.blend ]; then
  JOBS="before=$W/b/$SLUG.blend;after=$W/b/${SLUG}_fix.blend" RD=$W/r HDRI=$W/ph/$HDR GPU=$GPU PCT=$PCT SAMPLES=$SAMP SKIN_SAMPLES=$SKS \
    VIEWS=$VIEWS ST=$W/status.txt timeout 3000 ./$B/blender -b -P repo/runpod/char_fix_render.py > r/render.log 2>&1 < /dev/null
  grep -q ALL_RENDERS_DONE status.txt || st "RENDER_FAILED $(grep -E 'Error|Traceback' -A2 r/render.log | tail -c 300 | tr '\n' ' ')"
fi
cp b/${SLUG}_settings.json b/build.log b/fix.log r/ 2>/dev/null
tar czf out/result.tgz.part r && mv out/result.tgz.part out/result.tgz && st "PACKED $(du -h out/result.tgz | cut -f1) ALL DONE"
[ $DRYRUN = 1 ] && { wait $TIMER; st "DRYRUN end"; exit 0; }
sleep infinity
