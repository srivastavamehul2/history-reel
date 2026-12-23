"""Judge takes, keep the best per passage, cut them into lines with word times. usage: voice_pick.py slug [PASSAGE=seed ...]"""
import os, sys, difflib, glob, re, warnings; warnings.filterwarnings('ignore')
from common import *
import numpy as np, soundfile as sf, torch, librosa, parselmouth
os.add_dll_directory(str(TORCHLIB)); sys.path.insert(0, str(STUDIO / 'maya2-src'))
import distillmos; from faster_whisper import WhisperModel; from maya3.text import normalise_text
slug = sys.argv[1]; force = dict(a.split('=') for a in sys.argv[2:]); P = proj(slug); spec = load(P / 'reel.json'); hi = {l['id']: l['hi'] for l in spec['lines']}
wm = WhisperModel(str(STUDIO / 'models' / 'whisper'), device='cuda', compute_type='int8_float16'); dm = distillmos.ConvTransformerSQAModel().eval().cuda()
words = lambda t: norm(normalise_text(t, 'hi'))
R, hear = {}, {}
for g in passages(spec):
    k = ''.join(g); ref = norm(' '.join(hi[i] for i in g))
    for f in sorted(glob.glob(str(P / 'voice' / f'{k}_*.wav'))):
        x, sr = sf.read(f, dtype='float32'); b = librosa.resample(x, orig_sr=sr, target_sr=16000); b = b / np.abs(b).max() * .7
        s, _ = wm.transcribe(b, language='hi', beam_size=5, word_timestamps=True, condition_on_previous_text=False); s = list(s); txt = ' '.join(q.text for q in s)
        with torch.no_grad(): mos = float(dm(torch.tensor(b)[None].cuda()))
        p = parselmouth.Sound(x.astype(float), sr).to_pitch(pitch_floor=90, pitch_ceiling=450).selected_array['frequency']; p = p[p > 0]
        R[k, f] = dict(mos=round(mos, 2), acc=round(heard(ref, words(txt)), 3), f0=float(np.median(p)), dur=round(len(x) / sr, 1), txt=txt.strip()); hear[f] = s
med = np.median([r['f0'] for r in R.values()]); segs, clips, report = {}, {}, []
for g in passages(spec):
    k = ''.join(g); c = {f: r for (q, f), r in R.items() if q == k}
    # clear words first, then naturalness, then the same pitch as the rest so it sounds like one person
    score = lambda f: 8 * c[f]['acc'] + c[f]['mos'] - 2.5 * abs(np.log2(c[f]['f0'] / med)) - .04 * c[f]['dur']
    f = str(P / 'voice' / f'{k}_{force[k]}.wav') if k in force else max(c, key=score)
    for q in sorted(c, key=score, reverse=True): report.append(f"{'*' if q == f else ' '} {Path(q).stem:12} words {c[q]['acc']:.2f}  natural {c[q]['mos']:.2f}  pitch {c[q]['f0']:.0f}  {c[q]['dur']}s  {c[q]['txt']}")
    x, sr = sf.read(f, dtype='float32'); e = librosa.feature.rms(y=x, frame_length=480, hop_length=120)[0]; hop = 120 / sr; th = e.max() * .045; on = np.flatnonzero(e > th)
    lo = max(0, on[0] * hop - .03); hi_ = min(len(x) / sr, on[-1] * hop + .34)  # keep the soft tail of the last word
    x = x[int(lo * sr):int(hi_ * sr)]; e = librosa.feature.rms(y=x, frame_length=480, hop_length=120)[0]
    h, tm = [], []
    for q in hear[f]:
        for w in q.words:
            n = words(w.word)
            for i, y in enumerate(n): h.append(y); tm.append(w.start - lo + (w.end - w.start) * i / len(n))
    ref = norm(' '.join(hi[i] for i in g)); T = [None] * len(ref)
    for op, i0, i1, j0, j1 in difflib.SequenceMatcher(None, ref, h, autojunk=False).get_opcodes():
        for i in range(i0, i1):
            if j1 > j0: T[i] = tm[min(j1 - 1, j0 + int((i - i0) * (j1 - j0) / (i1 - i0)))]
    for i in range(len(T)):
        if T[i] is None: a = T[i - 1] if i else 0.; b = next((T[j] for j in range(i + 1, len(T)) if T[j] is not None), len(x) / sr); T[i] = a + (b - a) * .5
    for i in range(len(T)):  # the recogniser puts a word's start inside the pause before it: move to the sound
        a = max(0, int(T[i] / hop))
        if a < len(e) - 2 and e[max(0, a - 1):a + 6].max() < th * 1.3:
            b = a
            while b < len(e) - 1 and e[b] < th * 1.6: b += 1
            if b < len(e) - 2: T[i] = b * hop
    T = list(np.maximum.accumulate(np.maximum(T, 0))); quiet = e < th; pos = 0
    for l in g:
        n = len(norm(hi[l])); w = T[pos:pos + n]; t0 = max(0, w[0] - .04)
        if pos + n < len(T):
            j = int(T[pos + n] / hop) - 3
            while j > 0 and quiet[j]: j -= 1
            t1 = min(j * hop + .20, T[pos + n] - .02)
        else: t1 = len(x) / sr
        y = x[int(t0 * sr):int(t1 * sr)].copy(); w = [v - t0 for v in w]; r = quiet[int(t0 / hop):int(t1 / hop)]; cuts, i = [], 0
        while i < len(r):  # shorten long pauses only; the speech itself is never sped up
            if r[i]:
                j = i
                while j < len(r) and r[j]: j += 1
                d = (j - i) * hop
                if d > .24 and i > 0 and j < len(r): c_ = (d - .24) * .8; mid = (i + j) / 2 * hop; cuts.append((mid - c_ / 2, mid + c_ / 2))
                i = j
            else: i += 1
        out, last = [], 0.
        for a, b in cuts: out.append(y[int(last * sr):int(a * sr)]); last = b
        out.append(y[int(last * sr):]); m = int(.008 * sr); out = [u.copy() for u in out if len(u) > 2 * m]
        for u in out[:-1]: u[-m:] *= np.linspace(1, 0, m)
        for u in out[1:]: u[:m] *= np.linspace(0, 1, m)
        y = np.concatenate(out); w = [v - sum(max(0, min(v, b) - a) for a, b in cuts if v > a) for v in w]
        y = librosa.resample(y, orig_sr=sr, target_sr=48000).astype(float); m = 480; y[:m] *= np.linspace(0, 1, m); m = 2400; y[-m:] *= np.linspace(1, 0, m) ** 1.5
        clips[l] = y; segs[l] = dict(dur=round(len(y) / 48000, 3), w=[round(float(v), 3) for v in w]); pos += n
save(P / 'voice' / 'segs.json', segs); np.savez(P / 'voice' / 'clips.npz', **clips)
print('\n'.join(report)); c = Clock(spec, segs); print(f'voice {sum(v["dur"] for v in segs.values()):.1f}s, reel {c.total:.1f}s   (* = chosen; override with: voice slug AB=43)')
