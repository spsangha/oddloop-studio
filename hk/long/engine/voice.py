# Voice: one edge-tts call per line (en-US-AvaNeural, +4%), word timings, trimmed and joined, then the owner's B2 voice chain.
# usage: voice.py EP.py OUTDIR   -> OUTDIR/vo.wav (48 kHz mono, before final loudness) + OUTDIR/timing.json
import sys, os, json, asyncio, subprocess, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plan as PL

VOICE, RATE, SR = 'en-US-AvaNeural', '+4%', 48000
GAP, LEAD = 0.30, 0.05
B2 = ("[0:a]aresample=48000,asplit=2[d][r];[r]afftfilt=real='hypot(re,im)':imag='0':win_size=1024:overlap=0.875,"
      "highpass=f=350,lowpass=f=6000,volume=0.5[rb];[d]highpass=f=90,acompressor=threshold=-20dB:ratio=3:attack=5:release=60[dd];"
      "[dd][rb]amix=inputs=2:weights='1 0.28':normalize=0,equalizer=f=3200:t=q:w=1.2:g=3.5,equalizer=f=250:t=q:w=1:g=-2")


def tts(text, mp3):
    import edge_tts
    for i in range(8):
        try:
            async def go():
                c = edge_tts.Communicate(text, VOICE, rate=RATE, boundary='WordBoundary'); wb = []
                with open(mp3, 'wb') as f:
                    async for ch in c.stream():
                        if ch['type'] == 'audio': f.write(ch['data'])
                        elif ch['type'] == 'WordBoundary': wb.append([ch['text'], ch['offset'] / 1e7, (ch['offset'] + ch['duration']) / 1e7])
                return wb
            wb = asyncio.run(go())
            if os.path.getsize(mp3) > 2000 and wb: return wb
        except Exception as e: print('tts retry', i + 1, type(e).__name__, flush=True)
        time.sleep(3 * (i + 1))
    sys.exit('voice service gave no audio for: ' + text)


def decode(mp3):
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', mp3, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                                        capture_output=True, check=True).stdout, np.float32).copy()


def main():
    ep = PL.load_episode(sys.argv[1]); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    tmp = os.path.join(out, 'tts'); os.makedirs(tmp, exist_ok=True)
    pieces, lines = [], []
    t = LEAD
    pieces.append(np.zeros(int(LEAD * SR), np.float32))
    for i, l in enumerate(ep.L):
        text = l.get('say') or l['en']
        import hashlib
        hid = hashlib.md5((VOICE + RATE + text).encode()).hexdigest()[:12]
        mp3 = os.path.join(tmp, f'{hid}.mp3'); wbf = mp3 + '.json'
        if os.path.exists(wbf): wb = json.load(open(wbf))
        else: wb = tts(text, mp3); json.dump(wb, open(wbf, 'w'))
        a = decode(mp3)
        on = np.abs(a) > 0.008
        s0 = max(0, int(np.argmax(on)) - int(0.02 * SR)); s1 = min(len(a), len(a) - int(np.argmax(on[::-1])) + int(0.08 * SR))
        a = a[s0:s1]; off = s0 / SR
        d = len(a) / SR
        words = [{'w': w, 's': round(t + max(0, b - off), 3), 'e': round(t + min(d, e - off), 3)} for w, b, e in wb]
        lines.append({'i': i, 'start': round(t, 3), 'end': round(t + d, 3), 'words': words})
        gap = GAP + l.get('pause', 0)
        pieces.append(a); pieces.append(np.zeros(int(gap * SR), np.float32))
        t += d + gap
        print(i, round(d, 2), text[:50], flush=True)
    pieces.append(np.zeros(int(0.6 * SR), np.float32))
    full = np.concatenate(pieces); total = len(full) / SR
    raw = os.path.join(tmp, 'vo_dry.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', raw], input=full.tobytes(), check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-filter_complex', B2, '-ar', str(SR), '-ac', '1', '-c:a', 'pcm_s16le',
                    os.path.join(out, 'vo.wav')], check=True)
    json.dump({'lines': lines, 'total': round(total, 3), 'voice': VOICE, 'rate': RATE, 'fx': 'b2'}, open(os.path.join(out, 'timing.json'), 'w'), indent=0)
    print('total', round(total, 1), 's', flush=True)


if __name__ == '__main__':
    main()
