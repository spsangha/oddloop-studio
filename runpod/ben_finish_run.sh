#!/bin/bash
# ONE COMMAND, ONE POD: Ben finish v2 (9 Dec 2026). Rents one Secure GPU, uploads the cast while the pod sets up,
# builds Ben once, renders 18 views, DOWNLOADS, then terminates and checks no pods are left.
#   bash runpod/ben_finish_run.sh      (sandbox; needs /tmp/kwa.tgz, /tmp/rp_tok, the RunPod handle)
H=${RP_HANDLE:-custom-cred:82b568b8-93c9-412c-aa78-55b3b9ffc446@api.runpod.io}; T=$(cat /tmp/rp_tok); API=https://api.runpod.io/v2
rp(){ pplx credentials run $H -- curl -s "$@"; }
CAP=${CAP:-1.40}; BR=runpod-gpu; L=/tmp/bf_run.log; : > $L; log(){ echo "$(date +%H:%M:%S) $*" | tee -a $L; }
rp $API/billing/balance | head -c 300 >> $L; echo >> $L
# 1 machine: Ada cards first (RT cores -> OptiX; H100 has none and costs ~3x), then H100, then 4090; most vCPUs first
for v in 32 24 16; do for g in "NVIDIA RTX 6000 Ada Generation" "NVIDIA L40S" "NVIDIA L40" "NVIDIA H100 PCIe" "NVIDIA H100 80GB HBM3" "NVIDIA GeForce RTX 4090"; do
  case "$g" in *H100*) P=2.99;; *4090*) P=0.69;; *) P=0.99;; esac
  case "$g" in *H100*) MAXMIN=36;; *) MAXMIN=75;; esac   # owner 9 Dec: US$3 cap (first pod used ~0.23); : run until finish; timer is only a runaway guard
  python3 - "$g" $v "$T" $MAXMIN $BR > /tmp/bf_pod.json <<'P'
import json,sys
g,v,t,mm,br=sys.argv[1],int(sys.argv[2]),sys.argv[3],sys.argv[4],sys.argv[5]
print(json.dumps({"name":"kw-ben-finish","cloud":"SECURE","gpu":{"id":g,"count":1,"minVcpuCountPerGpu":v},
 "image":"runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04","disk":60,"ports":["8000/http"],
 "env":{"DROP_TOKEN":t,"BRANCH":br,"TH":"16","NW":"4","MAXMIN":mm,"SAMPLES":"512","NVIDIA_DRIVER_CAPABILITIES":"all"},
 "cmd":["bash","-c",f"curl -fsSL https://raw.githubusercontent.com/spsangha/oddloop-studio/{br}/runpod/ben_finish_pod.sh -o /b.sh && bash /b.sh > /workspace_boot.log 2>&1"]}))
P
  R=$(rp -X POST $API/pods -H 'content-type: application/json' -d @/tmp/bf_pod.json)
  ID=$(echo "$R" | python3 -c "import json,sys;print(json.load(sys.stdin).get('id') or '')" 2>/dev/null)
  [ -n "$ID" ] && { log "pod $ID $g vcpu>=$v self-remove ${MAXMIN}min"; break 2; }
done; done
[ -z "$ID" ] && { log "NO MACHINE AVAILABLE: $(echo $R | head -c 200)"; exit 2; }
echo $ID > /tmp/pod_id; U="https://$ID-8000.proxy.runpod.net"; TS=$(date +%s)
CPH=$(rp $API/pods/$ID | python3 -c "import json,sys;d=json.load(sys.stdin);print(d.get('cost') or d.get('costPerHr') or 1.0)" 2>/dev/null); log "cost/h $CPH"
LIM=$(python3 -c "print(int($CAP/float('${CPH:-1.0}')*3600))")
end(){ rp -X POST $API/pods/$ID/action -H 'content-type: application/json' -d '{"action":"terminate"}' >/dev/null 2>&1
       rp -X DELETE $API/pods/$ID >/dev/null 2>&1; sleep 5; log "terminated after $(( $(date +%s) - TS ))s; pods now: $(rp $API/pods | head -c 120)"; }
# 2 upload the cast while the pod installs Blender + textures
for i in $(seq 1 90); do curl -s -m 10 "$U/status?t=$T" | grep -q "drop server" && break; sleep 5; done
for i in 1 2 3; do c=$(curl -s -m 900 -T /tmp/kwa.tgz "$U/up?t=$T&n=kwa.tgz" -w '%{http_code}' -o /dev/null); log "upload $c"; [ "$c" = 200 ] && break; sleep 5; done
# 3 wait for DONE, never past the money cap
while :; do s=$(curl -s -m 10 "$U/status?t=$T"); echo "$s" | grep -qE "DONE|NO GPU" && break
  [ $(( $(date +%s) - TS )) -gt $(( MAXMIN * 60 - 120 )) ] && { log "RUNAWAY GUARD"; break; }; sleep 20; done
echo "$s" > /tmp/bf_status.txt; tail -30 /tmp/bf_status.txt >> $L
# 4 download BEFORE deleting the machine, then delete at once
mkdir -p /tmp/bf/final && curl -s -m 900 -o /tmp/bf/final/ben_finish.tgz "$U/out?t=$T&n=ben_finish.tgz"; log "download $(du -h /tmp/bf/final/ben_finish.tgz | cut -f1)"
end
log "machine seconds $(( $(date +%s) - TS )) at \$$CPH/h"
rp $API/billing/balance | head -c 300 >> $L; echo >> $L
log "ALL DONE"
