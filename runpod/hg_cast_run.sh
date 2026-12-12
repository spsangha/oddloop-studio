#!/bin/bash
# Whole HumGen cast on ONE pod:  bash runpod/hg_cast_run.sh      (DRY=1: dry run + pod request only)
#   1 free DRYRUN of hg_cast_pod.sh in the sandbox (owner rule: 3 entries = named / outfit / starting human, CPU)
#   2 cap = min(CAP, balance-KEEP)  3 ONE Secure H100 SXM  4 short-lived HG pack links  5 session.env (CHAR=hg_cast)
set -u; DRY=${DRY:-0}; CAP=${CAP:-17.00}; KEEP=${KEEP:-2.00}; BR=${BRANCH:-runpod-gpu}; SKIPDRY=${SKIPDRY:-0}
BL=/tmp/blender-4.2.3-linux-x64/blender; OSR=$(cd "$(dirname "$0")/.." && pwd)
H=${RP_HANDLE:-custom-cred:82b568b8-93c9-412c-aa78-55b3b9ffc446@api.runpod.io}; API=https://api.runpod.io/v2
rp(){ pplx credentials run $H -- curl -s "$@"; }
D=/tmp/cf/hg_cast; mkdir -p $D; L=$D/run.log; touch $L; log(){ echo "$(date -u +%H:%M:%S) $*" | tee -a $L; }
DSL="named_Ben outfit_male_Casual_Weekday female_Asian_Abby"
if [ $SKIPDRY != 1 ]; then
DW=/tmp/dryws; rm -rf $DW; mkdir -p $DW; DT=dry$RANDOM$RANDOM; DP=${DRY_PORT:-8767}
mkdir -p /tmp/hgs/addons; ln -sfn /tmp/hg/addon_off/HumGen3D /tmp/hgs/addons/HumGen3D
env DRYRUN=1 W=$DW KW_PORT=$DP DROP_TOKEN=$DT DRY_REPO=$OSR DRY_BL=$BL DRY_HGC=/tmp/hg/content DRY_HGS=/tmp/hgs \
    DRY_HDRI=${DRY_HDRI:-/tmp/bf/tex/killesberg_park_2k.hdr} DRY_SLUGS="$DSL" MAXMIN=1 bash $OSR/runpod/hg_cast_pod.sh > $D/dry_pod.log 2>&1 & DPID=$!
DU="http://127.0.0.1:$DP"; for i in $(seq 1 60); do curl -s -m 5 "$DU/status?t=$DT" | grep -q "drop server" && break; sleep 1; done
echo "none none" > $D/urls_dry.txt; c1=$(curl -s -m 60 -T $D/urls_dry.txt "$DU/up?t=$DT&n=urls.txt" -w '%{http_code}' -o /dev/null); rm -f $D/urls_dry.txt
log "dry upload $c1"
for i in $(seq 1 360); do curl -s -m 5 "$DU/status?t=$DT" | grep -q "DRYRUN: would idle" && break; sleep 5; done
curl -s -m 10 "$DU/status?t=$DT" > $D/dry_status.txt; ok=1; mkdir -p $D/dry; rm -rf $D/dry/*
for s in $DSL; do c=$(curl -s -m 120 -o $D/dry/$s.tgz "$DU/out?t=$DT&n=$s.tgz" -w '%{http_code}'); [ "$c" = 200 ] || { ok=0; log "dry no $s.tgz ($c)"; continue; }
  tar tzf $D/dry/$s.tgz > $D/dry/$s.lst; tar xzf $D/dry/$s.tgz -C $D/dry --wildcards '*.jpg' '*.json'; rm -f $D/dry/$s.tgz; done
wait $DPID; kill $(cat $DW/recv.pid 2>/dev/null) 2>/dev/null
nb=$(ls $D/dry/named_Ben/named_Ben_*.jpg 2>/dev/null | wc -l); no=$(ls $D/dry/outfit_male_Casual_Weekday/*_{front,three_quarter}.jpg 2>/dev/null | wc -l)
ns=$(ls $D/dry/female_Asian_Abby/female_Asian_Abby_*.jpg 2>/dev/null | wc -l); nl=$(ls $D/dry/*/lab_ref.jpg 2>/dev/null | wc -l)
log "dry views: named $nb/18, outfit $no/2, start $ns/3, lab refs $nl/2"
[ $nb = 18 ] && [ $no = 2 ] && [ $ns = 3 ] && [ $nl = 2 ] || ok=0
grep -qE "FAILED|VIEW_MISSING" $D/dry_status.txt && ok=0; grep -q "DRYRUN would run: runpodctl remove pod .*timer" $D/dry_status.txt || ok=0
[ "$c1" = 200 ] || ok=0
cp $DW/b/*_settings.json $D/dry/ 2>/dev/null; rm -rf $DW
[ $ok = 1 ] || { log "DRY RUN FAILED - no pod rented"; cat $D/dry_status.txt | tee -a $L; exit 3; }
log "pod-script DRYRUN PASS: 3 builds (named+variants, outfit, starting human), 23 views + 2 Lab pairs, download, self-remove timer printed"
fi
BAL=$(rp $API/billing/balance | python3 -c "import json,sys;print(json.load(sys.stdin).get('balanceAmount',0))")
LIMUSD=$(python3 -c "print(round(min($CAP, $BAL - $KEEP), 2))"); log "balance \$$BAL -> machine cap \$$LIMUSD"
python3 -c "import sys;sys.exit(0 if $LIMUSD > 2 else 1)" || { log "NOT ENOUGH BALANCE"; exit 4; }
mkreq(){ python3 - "$1" $2 "$(cat /tmp/rp_tok)" $3 "$BR" <<'P'
import json,sys
g,v,t,mm,br=sys.argv[1],int(sys.argv[2]),*sys.argv[3:]
print(json.dumps({"name":"kw-hg-cast","cloud":"SECURE","gpu":{"id":g,"count":1,"minVcpuCountPerGpu":v},
 "image":"runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04","disk":100,"ports":["8000/http"],
 "env":{"DROP_TOKEN":t,"BRANCH":br,"MAXMIN":mm,"NVIDIA_DRIVER_CAPABILITIES":"all"},
 "cmd":["bash","-c",f"curl -fsSL https://raw.githubusercontent.com/spsangha/oddloop-studio/{br}/runpod/hg_cast_pod.sh -o /b.sh && bash /b.sh > /workspace_boot.log 2>&1"]}))
P
}
G="NVIDIA H100 80GB HBM3"
if [ $DRY = 1 ]; then mkreq "$G" 16 60 | python3 -c "import json,sys;d=json.load(sys.stdin);d['env']['DROP_TOKEN']='***';print(json.dumps(d))" | tee -a $L; log "DRY OK (no pod)"; exit 0; fi
ID=""; for v in 16 12 8; do
  MM=$(python3 -c "print(int($LIMUSD/4.6*60))"); mkreq "$G" $v $MM > $D/pod.json
  R=$(rp -X POST $API/pods -H 'content-type: application/json' -d @$D/pod.json); ID=$(echo "$R" | python3 -c "import json,sys;print(json.load(sys.stdin).get('id') or '')" 2>/dev/null)
  [ -n "$ID" ] && { log "pod $ID $G vcpu>=$v guard ${MM}min"; break; } || log "no $G vcpu $v: $(echo $R | head -c 150)"
done; rm -f $D/pod.json
[ -z "$ID" ] && { log "NO MACHINE AVAILABLE"; exit 5; }
TS=$(date +%s); U="https://$ID-8000.proxy.runpod.net"; T=$(cat /tmp/rp_tok)
CPH=$(rp $API/pods/$ID | python3 -c "import json,sys;print(json.load(sys.stdin).get('cost') or 4.39)" 2>/dev/null); LIM=$(python3 -c "print(int($LIMUSD/$CPH*3600))")
printf 'ID=%s\nU=%s\nTS=%s\nCPH=%s\nLIM=%s\nSRC=hg\nOUTB=hg\n' $ID $U $TS $CPH $LIM > $D/session.env; log "cost/h \$$CPH, hard stop ${LIM}s"
for i in $(seq 1 200); do curl -s -m 10 "$U/status?t=$T" | grep -q "drop server" && break; sleep 3; done
log "pod: $(curl -s -m 10 "$U/status?t=$T" | tail -2 | tr '\n' ' ')"
: > $D/urls.txt
for a in Base_Humans_V4_1.hgpack Base_Hair_V4_1.hgpack Base_Clothes_V4_1.hgpack Base_Poses_V4_0.hgpack DPL_HGV4_Collab_V6_01.hgpack HumGen3D_V4_0_38.zip; do
  AID=$(gh api repos/spsangha/kw-assets/releases/tags/humgen-v4 -q ".assets[]|select(.name==\"$a\")|.id")
  LOC=$(GH_DEBUG=api timeout 40 gh api repos/spsangha/kw-assets/releases/assets/$AID -H "Accept: application/octet-stream" 2>&1 >/dev/null | grep -i "^< Location" | head -1 | sed 's/^< [Ll]ocation: //' | tr -d '\r')
  echo "$a $LOC" >> $D/urls.txt; done
log "links $(awk '{print $1, ($2 ~ /^https/ ? "ok" : "MISSING")}' $D/urls.txt | tr '\n' ' ')"
c=$(curl -s -m 60 -T $D/urls.txt "$U/up?t=$T&n=urls.txt" -w '%{http_code}' -o /dev/null); rm -f $D/urls.txt; log "links upload $c"
log "SESSION pod $ID up; sync: python3 runpod/hg_cast_sync.py; end: CHAR=hg_cast bash runpod/char_session.sh end"
