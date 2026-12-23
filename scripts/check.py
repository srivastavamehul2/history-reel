"""Check the finished file: every line heard, loudness, black/frozen frames, loop seam. Writes out/check.jpg. usage: check.py slug"""
import sys, subprocess, re
from common import *
import numpy as np, torch, os
from PIL import Image, ImageDraw
os.add_dll_directory(str(TORCHLIB)); sys.path.insert(0, str(STUDIO / 'maya2-src'))
from faster_whisper import WhisperModel; from maya3.text import normalise_text
slug = sys.argv[1]; P = proj(slug); spec = load(P / 'reel.json'); segs = load(P / 'voice' / 'segs.json'); C = Clock(spec, segs); v = str(P / 'out' / f'{slug}.mp4'); bad = []
b = np.frombuffer(subprocess.run([FF, '-loglevel', 'error', '-i', v, '-vn', '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout, '<f4'); m = WhisperModel(str(STUDIO / 'models' / 'whisper'), device='cuda', compute_type='int8_float16')
print('WHAT THE LISTENER HEARS (recogniser, over the music)')
for l in spec['lines']:
    k = l['id']; s, _ = m.transcribe(b[int(max(0, C.S[k] - .15) * 16000):int((C.end(k) + .25) * 16000)].copy(), language='hi', beam_size=5, condition_on_previous_text=False); t = ' '.join(q.text for q in s).strip(); r = heard(norm(l['hi']), norm(normalise_text(t, 'hi'))); print(f"{'  ' if r >= .85 else '? '}{k} {C.S[k]:5.1f}s {r:.2f}  {t}")
    if r < .85: bad.append(f'line {k} heard differently: compare it with the script above')
e = subprocess.run([FF, '-i', v, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1]); pk = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', e)[-1])
a = np.frombuffer(subprocess.run([FF, '-loglevel', 'error', '-i', v, '-vf', 'scale=108:192', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout, 'u1').reshape(-1, 192, 108, 3).astype(float); d = np.abs(np.diff(a, axis=0)).mean((1, 2, 3)); L = a.mean((1, 2, 3)); seam = np.abs(a[-1] - a[0]).mean()
cuts = {q['f0'] for q in load(P / 'data' / 'plates.json')}; dark = [i for i in range(len(a) // 30) if L[i * 30:(i + 1) * 30].mean() < 24]
print(f'\nLENGTH {len(a)/30:.1f}s   LOUDNESS {I} LUFS (want -16 to -13), peak {pk} dBFS   black frames {int((L < 3).sum())}   frozen {int((d < .02).sum())}   loop seam {seam:.1f} (neighbour {d[0]:.1f})')
if not -16.5 <= I <= -12.5: bad.append('loudness out of range')
if (L < 3).sum(): bad.append('black frames')
if (d < .02).sum() > 3: bad.append('frozen frames')
if seam > d[0] + 6: bad.append('the loop jumps')
if dark: bad.append(f'dark on a phone at seconds {dark}: raise "gain" on those shots')
n = 32; w, h = 216, 384; T = [min(len(a) / 30 - .05, i * (len(a) / 30) / (n - 1)) for i in range(n)]; S = Image.new('RGB', (w * 8, h * 4)); ps = [subprocess.Popen([FF, '-loglevel', 'error', '-ss', f'{t:.2f}', '-i', v, '-frames:v', '1', '-vf', f'scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE) for t in T]
for i, (p, t) in enumerate(zip(ps, T)):
    o = p.communicate()[0]
    if len(o) == w * h * 3: S.paste(Image.frombytes('RGB', (w, h), o), (i % 8 * w, i // 8 * h)); ImageDraw.Draw(S).text((i % 8 * w + 5, i // 8 * h + h - 13), f'{t:.1f}s', fill='yellow')
S.save(P / 'out' / 'check.jpg', quality=88); print('look at', P / 'out' / 'check.jpg'); print('\nALL AUTOMATIC CHECKS PASS' if not bad else '\nTO LOOK AT:\n- ' + '\n- '.join(bad))
