#!/bin/bash
# ONE COMMAND: Ben studio test on RunPod -> side-by-side sheet -> saved to GitHub -> machine deleted.
#   bash runpod/ben_studio_run.sh            (run from the sandbox; needs /tmp/kwa.tgz, /tmp/rp_tok, the RunPod handle)
H=${RP_HANDLE:-custom-cred:82b568b8-93c9-412c-aa78-55b3b9ffc446@api.runpod.io}; T=$(cat /tmp/rp_tok); API=https://api.runpod.io/v2
rp(){ pplx credentials run $H -- curl -s "$@"; }
SHA=$(git -C /tmp/osr rev-parse HEAD); L=/tmp/bs_run.log; : > $L; log(){ echo "$(date +%H:%M:%S) $*" | tee -a $L; }
# 1 best machine: most CPU first (frame setup is CPU-bound), Secure only (community GPUs failed 8 Dec)
for v in 32 24 16 12 8; do for g in "NVIDIA GeForce RTX 4090" "NVIDIA L40S" "NVIDIA RTX 6000 Ada Generation" "NVIDIA L40" "NVIDIA RTX 5000 Ada Generation" "NVIDIA RTX A6000" "NVIDIA A40" "NVIDIA RTX A5000" "NVIDIA RTX 4000 Ada Generation"; do
  python3 - "$g" $v "$SHA" "$T" > /tmp/bs_pod.json <<'P'
import json,sys
g,v,sha,t=sys.argv[1],int(sys.argv[2]),sys.argv[3],sys.argv[4]
print(json.dumps({"name":"kw-ben-studio","cloud":"SECURE","gpu":{"id":g,"count":1,"minVcpuCountPerGpu":v},
 "image":"runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04","disk":60,"ports":["8000/http"],
 "env":{"DROP_TOKEN":t,"BRANCH":"runpod-gpu","TH":"8","KW_REAL":"1","NVIDIA_DRIVER_CAPABILITIES":"all"},
 "cmd":["bash","-c",f"curl -fsSL https://raw.githubusercontent.com/spsangha/oddloop-studio/{sha}/runpod/ben_studio.sh -o /b.sh && bash /b.sh > /workspace_boot.log 2>&1"]}))
P
  ID=$(rp -X POST $API/pods -H 'content-type: application/json' -d @/tmp/bs_pod.json | python3 -c "import json,sys;print(json.load(sys.stdin).get('id') or '')")
  [ -n "$ID" ] && { log "pod $ID $g vcpu>=$v"; break 2; }
done; done
[ -z "$ID" ] && { log "NO MACHINE AVAILABLE"; exit 2; }
echo $ID > /tmp/pod_id; U="https://$ID-8000.proxy.runpod.net"
end(){ rp -X POST $API/pods/$ID/action -H 'content-type: application/json' -d '{"action":"terminate"}' >/dev/null; log "terminated; pods now: $(rp $API/pods | head -c 80)"; }
# 2 upload the cast
for i in $(seq 1 90); do curl -s -m 10 "$U/status?t=$T" | grep -q "drop server" && break; sleep 10; done
for i in 1 2 3; do c=$(curl -s -m 900 -T /tmp/kwa.tgz "$U/up?t=$T&n=kwa.tgz" -w '%{http_code}' -o /dev/null); log "upload $c"; [ "$c" = 200 ] && break; sleep 10; done
# 3 wait (one loop, 30 s, max 60 min)
for i in $(seq 1 120); do s=$(curl -s -m 10 "$U/status?t=$T"); echo "$s" | grep -qE "DONE|NO GPU" && break; sleep 30; done
echo "$s" | tail -6 >> $L
echo "$s" | grep -q DONE || { log "FAILED, see status"; mkdir -p /tmp/bs; curl -s "$U/status?t=$T" > /tmp/bs/status.txt; end; exit 3; }
# 4 download BEFORE deleting the machine (8 Dec lesson), then delete
mkdir -p /tmp/bs && curl -s -m 900 -o /tmp/bs/ben_studio.tgz "$U/out?t=$T&n=ben_studio.tgz" && tar xzf /tmp/bs/ben_studio.tgz -C /tmp/bs && log "downloaded $(ls /tmp/bs/now | wc -l)+$(ls /tmp/bs/studio | wc -l)"
end
# 5 side-by-side sheet + save to the private asset repo
python3 /tmp/osr/runpod/ben_sheet.py /tmp/bs && log "sheet ok"
D=/tmp/kw-assets/studio/ben_2026-12-09; mkdir -p $D && cp /tmp/bs/now/*.png /tmp/bs/studio/*.png /tmp/bs/sheet*.jpg $D/ 2>/dev/null
for f in $D/*.png; do mv "$f" "$D/$(basename $(dirname $(ls /tmp/bs/*/$(basename $f) | head -1)))_$(basename $f)" 2>/dev/null; done
cd /tmp/kw-assets && git add studio && git commit -qm "Ben studio test 9 Dec: now vs studio stills + sheet

Co-authored-by: Perplexity <noreply@perplexity.ai>" && git push -q origin HEAD && log "saved kw-assets $(git rev-parse --short HEAD)"
log "ALL DONE"
