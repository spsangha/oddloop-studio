#!/bin/bash
# KW episode SESSION pod (13 Dec): one pod, many jobs. Drop a command file and the pod runs it:
#   drop/cmd.txt = "stills ep_gallstones:70,180;ep_clamp:150"  -> out/stills_<n>.tgz  (status "STILLS DONE stills_<n>.tgz")
#                  "full ep_gallstones KindaWild_Gallstones.mp4" -> out/<file>.mp4    (status "FULL DONE <file>")
#                  "end"                                          -> pod removes itself
#   Every command does `git pull` first, so code fixes pushed to the branch are picked up without a new pod.
# Env: DROP_TOKEN BRANCH SAMPLES(stills) FSAMPLES(full) PCT_STILLS PAR TH MAXMIN IDLEMIN
# DRYRUN=1 (sandbox, free): W=<dir> DRY_BL=<blender> DRY_REPO=<repo>; no installs, no git, CPU, prints the terminate call.
W=${W:-/workspace}; mkdir -p $W/out $W/drop; cd $W
st(){ echo "$(date -u +%H:%M:%S) $*" >> $W/status.txt; }
DRY=${DRYRUN:-0}; T0=$(date +%s); MAXMIN=${MAXMIN:-90}; IDLEMIN=${IDLEMIN:-25}
bye(){ if [ $DRY = 1 ]; then st "DRYRUN would run: runpodctl remove pod \$RUNPOD_POD_ID ($1)"; else st "self-remove: $1"; runpodctl remove pod $RUNPOD_POD_ID; sleep infinity; fi; }
st boot
if [ $DRY = 1 ]; then
  cp $DRY_REPO/runpod/recv.py recv.py; (KW_W=$W python3 recv.py > recv.log 2>&1 & echo $! > recv.pid)
  B=$DRY_BL; ln -sfn $DRY_REPO repo
else
  curl -fsSL "https://raw.githubusercontent.com/spsangha/oddloop-studio/${BRANCH}/runpod/recv.py" -o recv.py && (python3 recv.py > recv.log 2>&1 &)
fi
st "drop server up"
# hard money guard runs from boot, independent of everything else
( sleep $((MAXMIN*60)); st "MAXMIN guard"; [ $DRY = 1 ] && st "DRYRUN would run: runpodctl remove pod (MAXMIN timer)" || runpodctl remove pod $RUNPOD_POD_ID ) &
[ $DRY = 1 ] && st "DRYRUN timer armed: runpodctl remove pod after ${MAXMIN} min"
if [ $DRY = 0 ]; then
  BD=blender-4.2.3-linux-x64; B=$W/$BD/blender
  ( apt-get update -qq && apt-get install -y -qq --no-install-recommends libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libxkbcommon0 libsm6 xz-utils unzip ) > apt.log 2>&1
  curl -fsSL --retry 3 -o b.tar.xz https://download.blender.org/release/Blender4.2/$BD.tar.xz && tar xf b.tar.xz && rm b.tar.xz
  st "blender ok $(ls -d $BD)"
  curl -fsSL --retry 4 -o mpfb.zip https://extensions.blender.org/download/sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/add-on-mpfb-v2.0.18.zip
  curl -fsSL --retry 4 -o mh.zip https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip
  $B -b --command extension install-file -r user_default -e mpfb.zip > mpfb.log 2>&1
  D="$HOME/.config/blender/4.2/extensions/.user/user_default/mpfb/data"; mkdir -p "$D"; unzip -q -o mh.zip -d "$D"
  st "mpfb ok skins=$(ls $D/skins | wc -l)"
  git clone -q --depth 1 --branch "$BRANCH" https://github.com/spsangha/oddloop-studio.git repo; st "repo ok"
  python3 -m pip install -q fonttools shapely numpy pillow imageio-ffmpeg edge-tts > pip.log 2>&1
  $B -b --python-expr "import bpy;p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='CUDA';p.get_devices();print('GPUS', len([d for d in p.devices if d.type=='CUDA']))" 2>&1 | grep -q "GPUS [1-9]" || { st "NO GPU - stopping"; bye "no gpu"; }
  export KW_GPU=1
fi
while [ ! -f drop/kwa.tgz.done ]; do sleep 3; done
mkdir -p kwa && tar xzf drop/kwa.tgz -C kwa && rm -f drop/kwa.tgz drop/kwa.tgz.done
st "cast ok files=$(ls kwa/humgen/cast | wc -l)"
export PYTHONDONTWRITEBYTECODE=1 KW_HEADS=humgen KW_HG_LIB=$W/kwa/humgen/cast KW_HG_TEX=$W/kwa/humgen/tex KW_HG_DRAPE=$W/kwa/humgen/drape ZK_TEX=$W/repo/assets/tex KW_HG_POSE=$W/kwa/humgen/pose KW_HG_MOTION=${KW_HG_MOTION:-0}
K=${PAR:-6}; TH=${TH:-3}; G=${RUNPOD_GPU_COUNT:-1}; NS=0
cd $W/repo
pull(){ [ $DRY = 1 ] && return; git fetch -q --depth 1 origin "$BRANCH" && git reset -q --hard FETCH_HEAD; st "code $(git rev-parse --short HEAD)"; }
# render frame list $2 (comma list) of episode $1 in K parallel copies into frames/
par(){ local ep=$1 list=$2; rm -rf frames; mkdir -p frames
  python3 - "$list" $K > $W/split.txt <<'P'
import sys; f=sys.argv[1].split(','); k=int(sys.argv[2]); k=max(1,min(k,len(f)))
for i in range(k): print(','.join(f[i::k]))
P
  local i=0 PIDS=''; while read -r part; do CUDA_VISIBLE_DEVICES=$((i % G)) ONLY=$part $B -b -t $TH -P loop/kw/$ep.py -- frames 0 1 > $W/r_${ep}_$i.log 2>&1 & PIDS="$PIDS $!"; i=$((i+1)); done < $W/split.txt
  wait $PIDS; }   # never bare `wait`: the MAXMIN guard is a background job too (13 Dec dry run hung on it)
LAST=$(date +%s)
while :; do
  if [ -f $W/drop/cmd.txt.done ]; then
    C=$(cat $W/drop/cmd.txt); rm -f $W/drop/cmd.txt $W/drop/cmd.txt.done; st "cmd: $C"; set -- $C; LAST=$(date +%s)
    case "$1" in
      end) bye "end command";;
      stills) pull; NS=$((NS+1)); rm -rf $W/stills; mkdir -p $W/stills; TS=$(date +%s)
        IFS=';' read -ra JOBS <<< "$2"
        for j in "${JOBS[@]}"; do ep=${j%%:*}; fl=${j#*:}
          [ $ep = ep_castsheet ] && export KW_NOCHECK=1 || unset KW_NOCHECK
          PCT=${PCT_STILLS:-60} SAMPLES=${SAMPLES:-48} par $ep $fl
          mkdir -p $W/stills/$ep; mv frames/*.png $W/stills/$ep/ 2>/dev/null; st "stills $ep $(ls $W/stills/$ep | wc -l)/$(echo $fl | tr ',' '\n' | wc -l)"; done
        grep -h "ARMC fix" $W/r_*.log > $W/stills/armc.txt 2>/dev/null
        (cd $W && tar czf out/stills_$NS.tgz stills r_*.log); rm -f $W/r_*.log
        st "STILLS DONE stills_$NS.tgz in $(( $(date +%s) - TS ))s";;
      full) pull; ep=$2; OUT=$3; TS=$(date +%s)
        PCT=100 $B -b -P loop/kw/$ep.py -- --cues cues.json > $W/cues.log 2>&1
        N=$(python3 -c "import json;c=json.load(open('cues.json'));print(round(c['duration']*c['fps']))")
        [ $DRY = 1 ] && N=${DRY_N:-2}
        rm -rf frames; mkdir -p frames; FP=''
        for i in $(seq 0 $((K-1))); do a=$((N*i/K)); b=$((N*(i+1)/K)); [ $a = $b ] && continue
          CUDA_VISIBLE_DEVICES=$((i % G)) PCT=${PCT_FULL:-100} SAMPLES=${FSAMPLES:-128} $B -b -t $TH -P loop/kw/$ep.py -- frames $a $b > $W/f$i.log 2>&1 & FP="$FP $!"; done
        st "full $ep x$K frames=$N started"
        while [ $(ls frames | wc -l) -lt $N ]; do sleep 30; st "frames $(ls frames | wc -l)/$N in $(( $(date +%s) - TS ))s"; pgrep -f "loop/kw/$ep.py -- frames" > /dev/null || { st "blenders exited early"; break; }; done
        wait $FP; st "render done $(ls frames | wc -l)/$N in $(( $(date +%s) - TS ))s"
        if [ $DRY = 1 ]; then touch $W/out/$OUT; else
          FF=$(python3 -c 'import imageio_ffmpeg as f; print(f.get_ffmpeg_exe())'); mkdir -p $HOME/bin; ln -sf $FF $HOME/bin/ffmpeg; export PATH=$HOME/bin:$PATH
          MU=$(python3 -c "import json;print(json.load(open('cues.json')).get('music') or 'sneaky_snitch')" 2>/dev/null)
          python3 loop/kw/post_kw.py frames cues.json assets/music/${MU:-sneaky_snitch}.mp3 "$OUT" > $W/post.log 2>&1; cp "$OUT"* $W/out/ 2>/dev/null
          grep -h "ARMC fix" $W/f*.log > $W/out/armc_full.txt 2>/dev/null; (cd $W && tar czf out/full_logs.tgz f*.log cues.log post.log)
          python3 - <<'P' 2>/dev/null
import glob,os
from PIL import Image
fs=sorted(glob.glob('frames/*.png'))
for f in fs[::12]: Image.open(f).convert('RGB').save('/workspace/out/chk_'+os.path.basename(f)[:-4]+'.jpg',quality=88)
P
          (cd $W/out && tar czf chk.tgz chk_*.jpg && rm -f chk_*.jpg); fi
        st "FULL DONE $OUT $(ls $W/out | tr '\n' ' ')";;
      *) st "unknown cmd";;
    esac; LAST=$(date +%s)
  fi
  [ $(( $(date +%s) - LAST )) -gt $((IDLEMIN*60)) ] && bye "idle ${IDLEMIN} min"
  [ $DRY = 1 ] && [ -f $W/drop/dryend ] && { st "DRYRUN session end"; exit 0; }
  sleep 3
done
