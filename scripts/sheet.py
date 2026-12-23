"""Contact sheets. usage: sheet.py slug pictures|clips [shot ...]"""
import sys, subprocess
from common import *
from PIL import Image, ImageDraw
slug, kind = sys.argv[1:3]; only = sys.argv[3:]; P = proj(slug); ids = [s['id'] for s in load(P / 'reel.json')['shots'] if 'clip' not in s and (not only or s['id'] in only)]; ids = list(dict.fromkeys(ids))
if kind == 'pictures':
    f = [q for k in ids for q in sorted((P / 'pictures').glob(f'{k}_*.png'))] if only else [P / 'init' / f'{k}.png' for k in ids]; f = [q for q in f if q.exists()]; w, h, c = 324, 576, 6
    S = Image.new('RGB', (w * min(c, len(f)), h * ((len(f) + c - 1) // c)))
    for i, q in enumerate(f): S.paste(Image.open(q).convert('RGB').resize((w, h)), (i % c * w, i // c * h)); ImageDraw.Draw(S).text((i % c * w + 6, i // c * h + 6), q.stem, fill='yellow')
    o = P / 'tmp' / 'pictures.jpg'
else:
    w, h, n = 198, 360, 9; R = []
    for k in ids:
        q = P / 'clips' / f'{k}.avi'
        if q.exists():
            r = subprocess.run([FF, '-loglevel', 'error', '-i', str(q), '-vf', f'scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout; N = len(r) // (w * h * 3); R.append((k, N, [(j, Image.frombytes('RGB', (w, h), r[j * w * h * 3:(j + 1) * w * h * 3])) for j in [round(i * (N - 1) / (n - 1)) for i in range(n)]]))
    outs = []
    for pg in range(0, len(R), 4):
        S = Image.new('RGB', (w * n, h * len(R[pg:pg + 4])))
        for y, (k, N, I) in enumerate(R[pg:pg + 4]):
            for x_, (j, im) in enumerate(I): S.paste(im, (x_ * w, y * h)); ImageDraw.Draw(S).text((x_ * w + 4, y * h + h - 12), f'f{j}', fill='yellow')
            ImageDraw.Draw(S).text((4, y * h + 4), k, fill='yellow')
        o = P / 'tmp' / f'clips{pg//4+1}.jpg'; S.save(o, quality=86); outs.append(str(o))
    print('look at', *outs, sep='\n  '); sys.exit()
o.parent.mkdir(exist_ok=True); S.save(o, quality=88); print('look at', o)
