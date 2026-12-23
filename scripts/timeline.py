"""reel.json + voice/segs.json -> every shot range, caption, title and music section. usage: timeline.py slug"""
import sys, re, glob
from common import *
import numpy as np
from scipy.io import wavfile
slug = sys.argv[1]; P = proj(slug); spec = load(P / 'reel.json'); segs = load(P / 'voice' / 'segs.json'); C = Clock(spec, segs); T = C.total; F = lambda x: int(round(x * FPS))
S = spec['shots']; st = [0.] + [max(.4, C.at(s['at']) - .16) for s in S[1:]]
bad = [S[i]['id'] for i in range(1, len(S)) if st[i] - st[i - 1] < .5]
if bad: print('WARNING: shots under half a second, retime them:', bad)
L = F(T) - 2; plates, need, LOOP = [], {}, 16
for i, s in enumerate(S):
    x = int(S[i + 1].get('fade', 7)) if i + 1 < len(S) else 0; b = F(st[i + 1]) + x if i + 1 < len(S) else L; a = F(st[i]); off = float(s.get('skip', 0))
    plates.append(dict(id=s['id'], f0=a, f1=b, t0=off)); need[s['id']] = max(need.get(s['id'], 0), b - a + int(off * FPS) + 1)
plates.append(dict(id=S[0]['id'], f0=F(T) - LOOP, f1=F(T), t0=round(-LOOP / FPS, 4)))  # last frames dissolve into the first, so the Short loops
save(P / 'data' / 'plates.json', plates); save(P / 'data' / 'need.json', need)
COL = {'*': 'g', '!': 'f', '~': 'i'}; caps = []
for li, l in enumerate(spec['lines']):
    k = l['id']; cards = l.get('caps', [])
    nxt = C.S[spec['lines'][li + 1]['id']] - .04 if li + 1 < len(spec['lines']) else T - .45
    rows_ = []
    for c in cards:
        o = {} if isinstance(c, list) else {q: v for q, v in c.items() if q != 'rows'}; rows = []
        for row in (c if isinstance(c, list) else c['rows']):
            r = []
            for ch in row.split(' / '):
                txt, n = re.match(r'(.*)@(\d+)$', ch).groups(); txt = txt.strip(); col = COL.get(txt[0], '') if txt[-1:] == txt[:1] else ''
                r.append(dict(w=txt.strip('*!~') if col else txt, t=round(C.at(f'{k}{n}'), 3), **({'c': col} if col else {})))
            rows.append(r)
        long = max(sum(len(q['w']) for q in r) + len(r) for r in rows); z = o.pop('z', 112 if long <= 13 else 100 if long <= 17 else 92 if long <= 21 else 84 if long <= 26 else 76)
        rows_.append(dict(s=round(rows[0][0]['t'] - .06, 3), lines=rows, z=z, y=o.pop('y', 1400 if len(rows) == 1 else 1390), **o))
    for i, c in enumerate(rows_): c['e'] = round(rows_[i + 1]['s'] - .01 if i + 1 < len(rows_) else min(nxt, C.end(k) + .45), 3); caps.append(c)
titles = []
for t in spec.get('titles', []):
    d = dict(t); d['s'] = round(C.at(t['at']), 3); d['e'] = round(C.at(t['until']), 3)
    if 'second' in t: d['s2'] = round(C.at(t['second']), 3)
    titles.append(d)
brand = load(STUDIO / 'brand.json') if (STUDIO / 'brand.json').exists() else {}  # {"handle": "@you", "logo": [{"d": svg path in a 100x100 box, "fill": "#fff"}]}
hookend = st[1] if len(st) > 1 else 2.2
save(P / 'data' / 'caps.json', dict(total=T, hook=spec['hook'], hookend=round(hookend, 3), handle=spec.get('handle', brand.get('handle', '')), logo=brand.get('logo'), caps=caps, titles=titles))
sec = []
for i, l in enumerate(spec['lines']):
    a = 0. if i == 0 else C.S[l['id']] - .20; m = l.get('mood', 'wonder')
    if sec and sec[-1]['mood'] == m: continue
    if sec: sec[-1]['t1'] = round(a, 3)
    sec.append(dict(mood=m, t0=round(a, 3)))
sec[-1]['t1'] = round(T, 3)
save(P / 'data' / 'music.json', dict(total=T, end=round(C.end(C.last), 3), sections=sec, shots=[dict(id=s['id'], t=round(a, 3), sfx=s.get('sfx', '')) for s, a in zip(S, st)]))
# lay the voice; last words that fall away are lifted so a phone speaker still carries them
c = np.load(P / 'voice' / 'clips.npz'); v = np.zeros(int((T + 3) * 48000))
for k, t in C.S.items():
    y = c[k].astype(float); g = .12 / np.sqrt((y[np.abs(y) > .02] ** 2).mean()); w = segs[k]['w'][-1]; n = np.arange(len(y)) / 48000; r = lambda a, b: np.sqrt((y[int(a * 48000):max(int(a * 48000) + 1, int(b * 48000))] ** 2).mean() + 1e-12)
    up = min(6., max(0., -20 * np.log10(r(w, min(w + .35, len(y) / 48000)) / r(0, max(w, .2))) - 6.)); y = y * (1 + (10 ** (up / 20) - 1) * np.clip((n - w + .06) / .08, 0, 1)); i = int(t * 48000); v[i:i + len(y)] += y * g
wavfile.write(P / 'data' / 'voice.wav', 48000, (np.clip(v, -1, 1) * 32767).astype('<i2'))
# one playback scene per shot
tpl = open(Path(__file__).parent / 'engine' / 'scene.glsl', encoding='utf8').read(); (P / 'sc').mkdir(exist_ok=True); FX = dict(fire=(1.2, 0.), dust=(0., .35), embers=(.8, .1), none=(0., 0.))
for s in S:
    k = s['id']; rel = f"library/frames/{Path(s['clip']).stem}" if 'clip' in s else f'img/{k}'; N = len(glob.glob(str((STUDIO if 'clip' in s else P) / rel / '*.jpg')))
    if not N: continue
    a0, b0 = s.get('use', [0, N]); n0 = min(b0, N) - a0; rate = min(30., 30. * (n0 - 1) / max(1, need[k] - 1)); slow = f' {30/rate:.1f}x slow' if rate < 29.5 else ''
    if slow: print(k, 'plays' + slow, '(fine for calm shots; for running or fire make a longer clip)' if rate < 17 else '')
    em, du = FX[s.get('fx', 'dust')]; z = s.get('zoom', [1.0, 1.05]); f = s.get('focus', [.5, .45])
    open(P / 'sc' / f'{k}.glsl', 'w').write(tpl.replace('@DIR@', rel).replace('@A@', str(a0)).replace('@N@', str(n0)).replace('@RATE@', f'{rate:.4f}').replace('@DUR@', f'{need[k]/30:.3f}').replace('@Z0@', f'{z[0]:.3f}').replace('@Z1@', f'{z[1]:.3f}').replace('@FX@', f'{f[0]:.3f}').replace('@FY@', f'{f[1]:.3f}').replace('@GAIN@', f"{s.get('gain', 1.2):.2f}").replace('@EM@', f'{em:.2f}').replace('@DU@', f'{du:.2f}'))
print(f'reel {T:.1f}s'); print('  '.join(f"{s['id']} {a:.1f}s ({need[s['id']]}f)" for s, a in zip(S, st)))
