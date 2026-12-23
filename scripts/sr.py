"""Sharpen each clip once to 1080x1920 frames. Trimming and slow motion happen live in the renderer. usage: sr.py slug [shot ...]"""
import sys, subprocess, time
from common import *
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
class Net(nn.Module):
    def __init__(s, nf=64, nc=32):
        super().__init__(); b = [nn.Conv2d(3, nf, 3, 1, 1), nn.PReLU(nf)]
        for _ in range(nc): b += [nn.Conv2d(nf, nf, 3, 1, 1), nn.PReLU(nf)]
        s.body = nn.ModuleList(b + [nn.Conv2d(nf, 48, 3, 1, 1)]); s.up = nn.PixelShuffle(4)
    def forward(s, x):
        o = x
        for l in s.body: o = l(o)
        return s.up(o) + F.interpolate(x, scale_factor=4, mode='nearest')
slug = sys.argv[1]; only = set(sys.argv[2:]); P = proj(slug); spec = load(P / 'reel.json'); m = None; ex = ThreadPoolExecutor(6); w, h = 704, 1280
def frames_dir(s): return (STUDIO / 'library' / 'frames' / Path(s['clip']).stem) if 'clip' in s else P / 'img' / s['id']
seen = set()
for s in spec['shots']:
    k = s['id']
    if only and k not in only: continue
    f = STUDIO / s['clip'] if 'clip' in s else P / 'clips' / f'{k}.avi'; d = frames_dir(s)
    if str(d) in seen: continue
    seen.add(str(d))
    if not f.exists(): print(k, 'has no clip yet'); continue
    stamp = str(f.stat().st_size)
    if (d / 'stamp.txt').exists() and (d / 'stamp.txt').read_text() == stamp: continue
    if m is None: m = Net(); m.load_state_dict(torch.load(STUDIO / 'models' / 'sr' / 'realesr-general-x4v3.pth', map_location='cpu', weights_only=True)['params']); m = m.half().cuda().eval()
    t = time.time(); r = subprocess.run([FF, '-loglevel', 'error', '-i', str(f), '-vf', f'scale={w}:{h}', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout; x = np.frombuffer(r, 'u1').reshape(-1, h, w, 3); d.mkdir(parents=True, exist_ok=True)
    for old in d.glob('*.jpg'): old.unlink()
    for i in range(len(x)):
        with torch.no_grad():
            q = torch.from_numpy(x[i].copy()).cuda().permute(2, 0, 1)[None].half() / 255; u = F.interpolate(m(q), size=(1920, 1056), mode='area'); l = F.interpolate(q, size=(1920, 1056), mode='bicubic'); y = (u * .65 + l * .35).clamp(0, 1); y = F.interpolate(y, size=(1964, 1080), mode='bicubic')[:, :, 22:1942]; y = (y[0].permute(1, 2, 0).float() * 255).round().clamp(0, 255).byte().cpu().numpy()
        ex.submit(lambda y=y, i=i, d=d: Image.fromarray(y).save(d / f'{i:04d}.jpg', quality=94))
    ex.shutdown(wait=True); ex = ThreadPoolExecutor(6); (d / 'stamp.txt').write_text(stamp); print(f'sharpened {k}: {len(x)} frames, {time.time()-t:.0f}s', flush=True)
