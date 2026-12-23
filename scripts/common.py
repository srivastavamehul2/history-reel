"""Shared helpers: studio paths, the reel.json spec, word indexing and time references."""
import json, os, re, sys
from pathlib import Path
STUDIO = Path(os.environ.get('REEL_STUDIO', Path.home() / 'reel-studio'))
FF = str(STUDIO / 'bin' / 'ffmpeg.exe')
PY = str(STUDIO / 'env' / 'Scripts' / 'python.exe')        # judge, sharpen, music, checks
PYV = str(STUDIO / 'envm' / 'Scripts' / 'python.exe')      # Maya 2 voice only
TORCHLIB = STUDIO / 'env' / 'Lib' / 'site-packages' / 'torch' / 'lib'
FPS = 30
def proj(slug): return STUDIO / 'projects' / slug
def load(p): return json.load(open(p, encoding='utf8'))
def save(p, d): Path(p).parent.mkdir(parents=True, exist_ok=True); json.dump(d, open(p, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
def norm(s):
    """Hindi text -> comparable words (nukta and chandrabindu folded, punctuation dropped)."""
    s = re.sub(r'[।?!.…,\'"“”‘’\-–—:;]', ' ', s).replace('़', '').replace('ँ', 'ं')
    return s.split()
def heard(ref, hyp):
    """0-1 match between script words and recognised words. A word the recogniser wrote in Latin letters (Oxford) counts as heard."""
    import difflib
    out = []
    for op, i0, i1, j0, j1 in difflib.SequenceMatcher(None, ref, hyp, autojunk=False).get_opcodes():
        h = hyp[j0:j1]
        if op == 'replace' and any(re.search('[A-Za-z]', w) for w in h): out += ref[i0:i1] if i1 - i0 <= j1 - j0 + 1 else h
        else: out += h
    return difflib.SequenceMatcher(None, ''.join(ref), ''.join(out)).ratio()
def passages(spec):
    """Lines are recorded in groups of up to ~26 words so the voice flows; long single takes drift."""
    if spec.get('passages'): return [list(p) for p in spec['passages']]
    out, cur, n = [], [], 0
    for l in spec['lines']:
        k = len(norm(l['hi']))
        if cur and n + k > 26: out.append(cur); cur, n = [], 0
        cur.append(l['id']); n += k
    return out + [cur]
REF = re.compile(r'^(start|[A-Z])(\d+)?(\.end)?([+-][\d.]+)?$')
class Clock:
    """Turns 'A', 'A6', 'A.end', 'C3+0.2' into seconds once the voice has been cut."""
    def __init__(s, spec, segs):
        s.V, s.S, t = segs, {}, .12
        d = spec.get('gap', .28)
        for i, l in enumerate(spec['lines']):
            s.S[l['id']] = t; last = i == len(spec['lines']) - 1
            t += segs[l['id']]['dur'] + l.get('gap', 1.25 if last else d)
        s.total = round(t * FPS) / FPS; s.last = spec['lines'][-1]['id']
    def end(s, k): return s.S[k] + s.V[k]['dur']
    def at(s, r):
        m = REF.match(str(r).strip())
        if not m: raise ValueError(f'bad time reference {r!r}: use start, A, A6, A.end, with optional +0.2')
        k, w, e, o = m.groups(); o = float(o or 0)
        if k == 'start': return 0. + o
        if e: return s.end(k) + o
        W = s.V[k]['w']; return s.S[k] + (W[min(int(w), len(W) - 1)] if w else 0.) + o
def problems(spec):
    """Everything that would break or embarrass the build, found before any GPU time is spent."""
    P, ids = [], [l['id'] for l in spec['lines']]; n = {l['id']: len(norm(l['hi'])) for l in spec['lines']}
    def ref(r, where):
        m = REF.match(str(r))
        if not m: P.append(f'{where}: bad time reference {r!r}'); return
        if m[1] != 'start' and m[1] not in n: P.append(f'{where}: no line {m[1]}')
        elif m[2] and int(m[2]) >= n[m[1]]: P.append(f'{where}: line {m[1]} has words 0-{n[m[1]]-1}, not {m[2]}')
    if len(set(ids)) != len(ids): P.append('duplicate line ids')
    for l in spec['lines']:
        if not re.fullmatch('[A-Z]', l['id']): P.append(f"line id {l['id']!r} must be one capital letter")
        if re.search(r'[0-9A-Za-z]', l['hi']): P.append(f"line {l['id']}: write numbers and English words in Devanagari, or the voice may misread them")
        for c in l.get('caps', []):
            for row in (c if isinstance(c, list) else c['rows']):
                for ch in row.split(' / '):
                    m = re.search(r'@(\d+)$', ch)
                    if not m: P.append(f"line {l['id']}: caption {ch!r} needs @wordnumber")
                    elif int(m[1]) >= n[l['id']]: P.append(f"line {l['id']}: caption {ch!r} points past the last word ({n[l['id']]-1})")
    S = spec['shots']
    if S[0]['at'] != 'start': P.append("the first shot must be at 'start'")
    for s in S:
        ref(s['at'], f"shot {s['id']}")
        if not re.fullmatch('[a-z0-9]+', s['id']): P.append(f"shot id {s['id']!r}: lowercase letters and digits only")
        if 'clip' in s:
            if not (STUDIO / s['clip']).exists(): P.append(f"shot {s['id']}: {s['clip']} not found in {STUDIO}")
        elif not (s.get('prompt') and s.get('motion')): P.append(f"shot {s['id']}: needs prompt and motion, or a library clip")
    for t in spec.get('titles', []): ref(t['at'], 'title'); ref(t['until'], 'title')
    return P
def estimate(spec):
    w = sum(len(norm(l['hi'])) for l in spec['lines']); return w, round(w / 2.5 + .28 * (len(spec['lines']) - 1) + 1.4, 1)
