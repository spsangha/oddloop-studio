# QA for the tornado Short: transcript vs script numbers, loudness, flicker, metadata.
import sys, json, subprocess, re, os
import numpy as np
MP4, SCRIPT = sys.argv[1], sys.argv[2]
out = {}
from faster_whisper import WhisperModel
m = WhisperModel('small.en', device='cpu', compute_type='int8')
pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', MP4, '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True).stdout
segs, _ = m.transcribe(np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0, word_timestamps=False, beam_size=5)
txt = ' '.join(s.text.strip() for s in segs); out['transcript'] = txt
NUMS = ['1,200', '3 out of every 4', '3 tornadoes a day', '3,000 miles', '2.2', '10,000', '60 miles', '1.3', '1948', 'Five days']
norm = lambda s: re.sub(r'[^a-z0-9.]', '', s.lower().replace('three', '3').replace('four', '4').replace('five', '5'))
out['numbers'] = {n: norm(n) in norm(txt) for n in NUMS}
r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', MP4, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
out['lufs'] = re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1]; out['true_peak'] = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', r)[-1]
p = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:format_tags:stream_tags', '-of', 'json', MP4], capture_output=True, text=True).stdout
out['probe'] = json.loads(p)
# flicker: per-frame mean luma at 64x114
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', MP4, '-vf', 'scale=64:114,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
y = np.frombuffer(raw, np.uint8).reshape(-1, 114, 64).astype(np.float32)
mu = y.mean((1, 2)); d = np.abs(np.diff(mu))
cues = json.load(open('cues.json')); fps = cues['fps']; cuts = set(int(round(t * fps)) for t in cues['shots'])
spikes = [int(i + 1) for i in np.where(d > 6)[0] if not any(abs(i + 1 - c) <= 1 for c in cuts)]
# flicker = up-down-up within 3 frames
flick = [i for i in spikes if i + 2 < len(mu) and abs(mu[i + 1] - mu[i - 1]) < 2]
out['luma_jumps_not_at_cuts'] = spikes[:50]; out['flicker_frames'] = flick[:50]
json.dump(out, open('qa/qa.json', 'w'), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != 'probe'}, indent=1))
