#!/bin/bash
# ONE RunPod H100 pod: the whole HumGen cast in a single run (named 18 views > all 47 outfits > every starting human).
# Env: DROP_TOKEN BRANCH MAXMIN   Upload: urls.txt (short-lived HG pack links; never a token).
#   build workers (NB parallel Blender processes, plan order)  -> $W/b/<slug>.blend (+ _ref, __smile/__surprised/__walking)
#   render workers (NR, one OptiX GPU, kernels warm)            -> $W/out/<slug>.tgz, status CHAR_DONE / CHAR_FAILED
#   the sandbox downloads each tgz as it lands (hg_cast_sync.py) and can drop $W/q/<idx>__<slug>.ready again for re-renders.
# DRYRUN=1: the SAME script in the sandbox (W, DRY_REPO, DRY_BL, DRY_HGC, DRY_HGS, DRY_HDRI, DRY_SLUGS): CPU, 1 sample,
#   10% res, every `runpodctl remove` only printed.
DRYRUN=${DRYRUN:-0}; W=${W:-/workspace}; [ $DRYRUN = 1 ] && [ "$W" = /workspace ] && { echo "DRYRUN needs W=<sandbox dir>"; exit 2; }
export KW_W=$W; mkdir -p $W/out $W/r $W/b $W/q; cd $W
st(){ echo "$(date -u +%H:%M:%S) $*" >> $W/status.txt; }
rmpod(){ if [ $DRYRUN = 1 ]; then st "DRYRUN would run: runpodctl remove pod ${RUNPOD_POD_ID:-<id>} ($1)"; else runpodctl remove pod $RUNPOD_POD_ID; fi; }
st "boot hg_cast dryrun=$DRYRUN"
TSEC=$(( ${MAXMIN:-120} * 60 )); [ $DRYRUN = 1 ] && TSEC=3
( sleep $TSEC && { st "SELF-REMOVE timer fired"; rmpod timer; } ) &
B=blender-4.2.3-linux-x64; HDR=studio_small_09_2k.hdr; HDRI2=hotel_room_2k.hdr
if [ $DRYRUN = 1 ]; then
  ln -sfn ${DRY_REPO:?} repo; ln -sfn $(dirname ${DRY_BL:?}) $B; cp repo/runpod/recv.py recv.py; mkdir -p ph; ln -sfn ${DRY_HDRI:?} ph/$HDR; ln -sfn ${DRY_HDRI:?} ph/$HDRI2
  st "repo ok (local)"; GPU=0; PCT=10; NB=1; NR=1
  echo '{"views": ["front", "three_quarter", "face"], "samples_body": 1, "samples_face": 1}' > ctl.json
else
  curl -fsSL "https://raw.githubusercontent.com/spsangha/oddloop-studio/${BRANCH}/runpod/recv.py" -o recv.py; GPU=1; PCT=100; NB=${NB:-6}; NR=${NR:-2}
  echo '{"views": ["front", "three_quarter", "face"], "samples_body": 256, "samples_face": 384,
         "samples_body_named": 512, "samples_face_named": 512, "samples_body_outfit": 384, "samples_face_outfit": 384}' > ctl.json
fi
(python3 recv.py > recv.log 2>&1 & echo $! > recv.pid)
st "drop server up"
if [ $DRYRUN != 1 ]; then
( apt-get update -qq && apt-get install -y -qq --no-install-recommends libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libxkbcommon0 libsm6 xz-utils ) > apt.log 2>&1 & P1=$!
( curl -fsSL --retry 3 -o b.tar.xz https://download.blender.org/release/Blender4.2/$B.tar.xz && tar xf b.tar.xz && rm b.tar.xz ) & P2=$!
git clone -q --depth 1 --branch "$BRANCH" https://github.com/spsangha/oddloop-studio.git repo && st "repo ok $(git -C repo rev-parse --short HEAD)"
mkdir -p ph; for h in $HDR $HDRI2; do curl -fsSL --retry 3 -o ph/$h https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/$h && st "hdri ok $h"; done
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
  wait $DLP    # only the downloads (bare `wait` also waits for the warm-up and the self-remove timer: 9 Dec bug)
  rm -f drop/urls.txt
  python3 - <<'P'
import zipfile, glob, os
for f in glob.glob('hg/*.hgpack'): zipfile.ZipFile(f).extractall('hg/content'); os.remove(f)
for f in glob.glob('hg/HumGen3D*.zip'): zipfile.ZipFile(f).extractall('hgs/addons'); os.remove(f)
P
  ls hgs/addons/HumGen3D/__init__.py > /dev/null && st "HG packs ok $(( $(date +%s) - T1 ))s, content $(du -sh hg/content | cut -f1)" || { st "HG INSTALL FAILED"; }
fi
export BLENDER_USER_SCRIPTS=$W/hgs HG_CONTENT=$W/hg/content
# build list in plan order (priority: named, outfits, starting humans)
python3 - "${DRY_SLUGS:-}" > slugs.txt <<'P'
import json, sys
d = json.load(open('repo/runpod/hg_cast_plan.json')); want = sys.argv[1].split()
for i, c in enumerate(d):
    if not want or c['slug'] in want: print(f"{i:03d} {c['slug']}")
P
st "plan $(wc -l < slugs.txt) builds"
cat > build1.sh <<P
#!/bin/bash
i=\$1; s=\$2; T=\$(date +%s)
timeout 900 ./$B/blender -b -P repo/runpod/hg_cast.py > b/\$s.log 2>&1 < /dev/null
grep -v "Vertex not in group" b/\$s.log > b/\$s.log2; mv b/\$s.log2 b/\$s.log
if [ -f b/\$s.blend ] && [ -f b/\${s}_settings.json ]; then touch q/\${i}__\$s.ready; echo "\$(date -u +%H:%M:%S) BUILT \$s \$(( \$(date +%s) - T ))s \$(grep -o 'checks_pass": [a-z]*' b/\${s}_settings.json)" >> status.txt
else echo "\$(date -u +%H:%M:%S) BUILD_FAILED \$s \$(tail -c 200 b/\$s.log | tr '\n' ' ')" >> status.txt; fi
P
chmod +x build1.sh
( T1=$(date +%s); while read -r i s; do echo "$i $s"; done < slugs.txt | xargs -P $NB -L 1 bash -c 'SLUG=$1 OUTD='$W'/b ./build1.sh $0 $1'; touch q/builds.done; st "builds done $(( $(date +%s) - T1 ))s" ) & BLDP=$!
[ $DRYRUN != 1 ] && wait $WUP
RP=""; for k in $(seq 1 $NR); do
  W=$W HDRI=$W/ph/$HDR HDRI_INDOOR=$W/ph/$HDRI2 GPU=$GPU PCT=$PCT SKIN_SAMPLES=$([ $DRYRUN = 1 ] && echo 1 || echo 256) WID=$k ./$B/blender -b -P repo/runpod/hg_cast_render.py > render_$k.log 2>&1 &
  RP="$RP $!"; done
wait $BLDP $RP
st "ALL DONE $(ls out/*.tgz 2>/dev/null | wc -l) packs"
[ $DRYRUN = 1 ] && { st "DRYRUN: would idle for re-renders until end_session / timer"; exit 0; }
# stay up for Lab re-renders the sandbox requests (it drops q/<idx>__<slug>.ready again, then rerun.go)
while [ ! -f $W/end_session ]; do
  if [ -f drop/rerun.txt.done ]; then rm -f q/builds.done
    while read -r i s; do touch q/${i}__$s.ready; done < drop/rerun.txt; rm -f drop/rerun.txt drop/rerun.txt.done; touch q/builds.done
    W=$W HDRI=$W/ph/$HDR HDRI_INDOOR=$W/ph/$HDRI2 GPU=1 PCT=100 WID=9 ./$B/blender -b -P repo/runpod/hg_cast_render.py > render_9.log 2>&1; st "RERUN DONE"; fi
  sleep 5; done
st "session end requested"; sleep infinity
