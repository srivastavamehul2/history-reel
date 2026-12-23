#!/usr/bin/env python
"""One command per stage of a reel. Everything is cached: re-running a stage only redoes what changed.
  reel.py new SLUG                      create projects/SLUG/reel.json from the example
  reel.py words SLUG                    show every Hindi word with its number (for captions and shot times)
  reel.py plan SLUG                     check reel.json and estimate the length; no GPU
  reel.py voice SLUG [AB=43 ...]        record, judge, choose and cut the narration (AB=43 forces take 43 for passage AB)
  reel.py pictures SLUG [shot[:seed] ..] paint the shots, then a contact sheet
  reel.py pick SLUG shot seed           go back to an earlier picture of a shot
  reel.py clips SLUG [shot[:seed] ..]   turn pictures into video and sharpen, then contact sheets
  reel.py build SLUG                    captions, music, render, assemble, check, phone copy
  reel.py keep SLUG shot "tags"         save a good clip to the shared library for later reels
  reel.py library                       list reusable clips"""
import sys, os, subprocess, time, json, base64, shutil, urllib.request, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
HERE = Path(__file__).parent; env = {**os.environ, 'PYTHONIOENCODING': 'utf8', 'PYTHONUTF8': '1', 'HF_HOME': str(STUDIO / 'hf'), 'HF_HUB_OFFLINE': '1', 'HF_HUB_DISABLE_PROGRESS_BARS': '1', 'TRANSFORMERS_VERBOSITY': 'error', 'USE_HUB_KERNELS': '0', 'PATH': f"{TORCHLIB}{os.pathsep}{STUDIO/'bin'/'sd'}{os.pathsep}{os.environ['PATH']}"}
def run(py, script, *a):
    r = subprocess.run([py, '-W', 'ignore', str(HERE / script), *map(str, a)], env=env)
    if r.returncode: sys.exit(f'{script} failed')
def spec_of(slug):
    f = proj(slug) / 'reel.json'
    if not f.exists(): sys.exit(f'no {f}: run  reel.py new {slug}')
    return load(f)
def ask(a, shots):
    """'shot' or 'shot:seed' arguments -> [(shot, seed or None)]"""
    ids = [s['id'] for s in shots]; o = []
    for q in a:
        k, _, n = q.partition(':')
        if k not in ids: sys.exit(f'no shot {k!r}; shots needing work: {" ".join(ids)}')
        o.append((k, int(n) if n else None))
    return o
def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    sys.stdout.reconfigure(encoding='utf8'); cmd, a = sys.argv[1], sys.argv[2:]; t0 = time.time(); IDX = STUDIO / 'library' / 'index.json'
    if cmd == 'library':
        for q in load(IDX): print(f"library/{q['file']:18} {q['frames']:>3} frames  {q['about']}")
        return
    if not a: sys.exit(__doc__)
    slug = a[0]; P = proj(slug); a = a[1:]
    if cmd == 'new':
        if (P / 'reel.json').exists(): sys.exit(f'{P} already exists')
        P.mkdir(parents=True); shutil.copy(HERE.parent / 'assets' / 'example.json', P / 'reel.json'); print(P / 'reel.json'); return
    spec = spec_of(slug)
    for d in ('voice', 'pictures', 'init', 'clips', 'img', 'sc', 'data', 'plates', 'tmp', 'out'): (P / d).mkdir(exist_ok=True)
    own = [s for s in {s['id']: s for s in reversed(spec['shots'])}.values() if 'clip' not in s][::-1]; by = {s['id']: s for s in own}
    if cmd == 'words':
        for l in spec['lines']: print(l['id'], ' '.join(f'{w}·{i}' for i, w in enumerate(norm(l['hi']))))
        return
    p = problems(spec)
    if cmd == 'plan' or p:
        w, s = estimate(spec); print(f'{w} words, about {s:.0f} seconds; {len(spec["shots"])} shots, {len(own)} new; recorded as {" ".join("".join(g) for g in passages(spec))}'); print('\n'.join('FIX: ' + q for q in p) or 'reel.json is ready')
        if p or cmd == 'plan': sys.exit(1 if p else 0)
    if cmd == 'voice':
        if not a: run(PYV, 'voice_gen.py', slug)
        run(PY, 'voice_pick.py', slug, *a); run(PY, 'timeline.py', slug)
    elif cmd == 'pictures':
        Z = STUDIO / 'models' / 'zimage'; todo = ask(a, own) or [(s['id'], None) for s in own if not (P / 'init' / f"{s['id']}.png").exists()]
        if todo:
            log = open(P / 'tmp' / 'pictures.log', 'w'); srv = subprocess.Popen([str(STUDIO / 'bin' / 'sd' / 'sd-server.exe'), '--listen-ip', '127.0.0.1', '--listen-port', '7871', '--diffusion-model', str(Z / 'z_image_turbo-Q4_K.gguf'), '--llm', str(Z / 'Qwen3-4B-Q4_K_M.gguf'), '--vae', str(Z / 'split_files/vae/ae.safetensors'), '--diffusion-fa', '--offload-to-cpu', '--cfg-scale', '1.0', '--steps', '8'], stdout=log, stderr=log, env=env)
            try:
                for i in range(60):
                    try: urllib.request.urlopen('http://127.0.0.1:7871/', timeout=2); break
                    except urllib.error.HTTPError: break
                    except Exception: time.sleep(1)
                for k, n in todo:
                    n = n if n is not None else 1 + max([int(f.stem.split('_')[1]) for f in (P / 'pictures').glob(f'{k}_*.png')] or [0]); t = time.time()
                    b = json.dumps(dict(prompt=by[k]['prompt'].rstrip('. ') + '. ' + spec.get('look', 'Cinematic film still, 35mm, photorealistic, rich shadows, fine film grain, vertical 9:16 frame, no text, no watermark.'), width=864, height=1536, steps=8, cfg_scale=1.0, seed=n, batch_size=1)).encode()
                    r = json.load(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:7871/sdapi/v1/txt2img', b, {'Content-Type': 'application/json'}), timeout=300)); f = P / 'pictures' / f'{k}_{n}.png'; f.write_bytes(base64.b64decode(r['images'][0].split(',')[-1])); shutil.copy(f, P / 'init' / f'{k}.png'); print(f'picture {k}:{n} {time.time()-t:.0f}s', flush=True)
            finally: srv.terminate(); srv.wait()
        run(PY, 'sheet.py', slug, 'pictures', *[k for k, _ in todo] if a else [])
    elif cmd == 'pick': shutil.copy(P / 'pictures' / f'{a[0]}_{a[1]}.png', P / 'init' / f'{a[0]}.png'); print('picked', a[0], a[1], '- now rerun: clips', slug, a[0])
    elif cmd == 'clips':
        run(PY, 'timeline.py', slug); need = load(P / 'data' / 'need.json'); W = STUDIO / 'models' / 'wan'; todo = ask(a, own) or [(s['id'], None) for s in own if not (P / 'clips' / f"{s['id']}.avi").exists()]; sr = None
        for k, n in todo:
            if not (P / 'init' / f'{k}.png').exists(): print(k, 'has no picture yet'); continue
            n = n if n is not None else 1 + max([int(f.stem.split('_')[1]) for f in (P / 'clips').glob(f'{k}_*.avi')] or [0]); fr = min(121, max(33, 4 * math.ceil((need[k] + 1) / 4) + 1)); t = time.time(); o = P / 'clips' / f'{k}_{n}.avi'
            with open(P / 'tmp' / f'{k}_{n}.log', 'w') as log: r = subprocess.run([str(STUDIO / 'bin' / 'sd' / 'sd-cli.exe'), '-M', 'vid_gen', '--diffusion-model', str(W / 'Wan2_2-TI2V-5B-Turbo-Q5_K_M.gguf'), '--vae', str(W / 'VAE/Wan2.2_VAE.safetensors'), '--tae', str(W / 'taew2_2.safetensors'), '--t5xxl', str(W / 'umt5-xxl-encoder-Q4_K_M.gguf'), '-i', str(P / 'init' / f'{k}.png'), '-p', by[k]['motion'].rstrip('. ') + '. Steady cinematic shot, natural real-time motion, realistic, high detail.', '--cfg-scale', '1.0', '--sampling-method', 'euler', '--steps', '4', '--flow-shift', '5.0', '-W', '704', '-H', '1280', '--video-frames', str(fr), '--fps', '24', '--seed', str(n), '--diffusion-fa', '--offload-to-cpu', '--vae-tiling', '--vae-tile-size', '448x512', '--vae-tile-overlap', '0.25', '-o', str(o)], stdout=log, stderr=log, env=env)
            if r.returncode or not o.exists(): print(f'clip {k}:{n} FAILED, see tmp/{k}_{n}.log', flush=True); continue
            shutil.copy(o, P / 'clips' / f'{k}.avi'); print(f'clip {k}:{n} {fr} frames {time.time()-t:.0f}s', flush=True)
        run(PY, 'sr.py', slug); run(PY, 'sheet.py', slug, 'clips', *[k for k, _ in todo] if a else [])
    elif cmd == 'build':
        run(PY, 'timeline.py', slug); run(PY, 'sr.py', slug); run(PY, 'timeline.py', slug); pl = load(P / 'data' / 'plates.json'); T = pl[-1]['f1']; miss = {q['id'] for q in pl if not (P / 'sc' / f"{q['id']}.glsl").exists()}
        if miss: sys.exit(f'no clip for: {" ".join(sorted(miss))}')
        ev = {**env, 'PROJ': str(P).replace('\\', '/'), 'STUDIO': str(STUDIO).replace('\\', '/'), 'FF': FF}; J = [([q['id'], q['f0'], q['f1'], q['t0'], 4, 1080, 1920, str(P / 'plates' / f'p{i}.mp4')], {}) for i, q in enumerate(pl)] + [(['ov%d' % j, T * j // 6, T * (j + 1) // 6, 0, 1, 1080, 1920, str(P / 'plates' / f'ov{j}.mov')], {'PAGE': 'overlay.html'}) for j in range(6)]
        t1 = time.time(); mus = subprocess.Popen([PY, '-W', 'ignore', str(HERE / 'score.py'), slug], env=env); live = []; fail = False
        while J or live:
            while J and len(live) < 5: c, e = J.pop(0); live.append(subprocess.Popen(['node', str(HERE / 'engine' / 'render.mjs'), 'clip', *map(str, c)], env={**ev, **e}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
            for q in live[:]:
                if q.poll() is not None:
                    live.remove(q); o = q.stdout.read()
                    if q.returncode or 'ERR' in o: print(o[:900]); fail = True
            time.sleep(.2)
        if mus.wait() or fail: sys.exit('render or music failed, see above')
        print(f'rendered in {time.time()-t1:.0f}s', flush=True); c = [FF, '-y', '-loglevel', 'error']; f = []
        for i, q in enumerate(pl): c += ['-i', str(P / 'plates' / f'p{i}.mp4')]; f.append(f"[{i}:v]fps=30,settb=1/30,setpts=N,trim=end_frame={q['f1']-q['f0']},format=yuv444p[v{i}]")
        n = len(pl); f.append(''.join(f'[{n+j}:v]' for j in range(6)) + 'concat=n=6:v=1,fps=30,settb=1/30,setpts=N,format=rgba[ov]'); cur = 'v0'
        for j in range(6): c += ['-i', str(P / 'plates' / f'ov{j}.mov')]
        for i in range(1, n): d = max(1, pl[i - 1]['f1'] - pl[i]['f0']); f.append(f"[{cur}][v{i}]xfade=transition=fade:duration={d/30:.5f}:offset={pl[i]['f0']/30:.5f}[x{i}]"); cur = f'x{i}'
        f.append(f'[{cur}][ov]overlay=format=yuv444:eof_action=pass,noise=c0s=3:c0f=t,scale=in_color_matrix=bt601:out_color_matrix=bt709:flags=accurate_rnd,format=yuv420p,trim=end_frame={T}[v]'); tag = ['-profile:v', 'high', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709']; out = P / 'out' / f'{slug}.mp4'
        r = subprocess.run(c + ['-i', str(P / 'data' / 'mix.wav'), '-filter_complex', ';'.join(f), '-map', '[v]', '-map', f'{n+6}:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-maxrate', '14M', '-bufsize', '28M', *tag, '-r', '30', '-c:a', 'aac', '-b:a', '256k', '-t', f'{T/30:.4f}', '-movflags', '+faststart', str(out)])
        if r.returncode: sys.exit('assembly failed')
        print(f'assembled at {time.time()-t1:.0f}s', flush=True); kb = min(6000, int(24.5 * 8000 / (T / 30)) - 200)  # phone copy stays under the 30 MB sending limit
        ph = subprocess.Popen([FF, '-y', '-loglevel', 'error', '-i', str(out), '-c:v', 'libx264', '-preset', 'medium', '-b:v', f'{kb}k', '-maxrate', f'{int(kb*1.5)}k', '-bufsize', f'{kb*3}k', *tag, '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', str(P / 'out' / f'{slug}-phone.mp4')]); run(PY, 'check.py', slug); ph.wait()
        for q in (out, P / 'out' / f'{slug}-phone.mp4'): print(q, f'{q.stat().st_size/1e6:.0f} MB')
    elif cmd == 'keep':
        k, about = a[0], a[1]; L = load(IDX) if IDX.exists() else []; n = f'{slug}-{k}.avi'; shutil.copy(P / 'clips' / f'{k}.avi', STUDIO / 'library' / n); shutil.copytree(P / 'img' / k, STUDIO / 'library' / 'frames' / Path(n).stem, dirs_exist_ok=True); L = [q for q in L if q['file'] != n] + [dict(file=n, frames=len(list((P / 'img' / k).glob('*.jpg'))), about=about)]; save(IDX, L); print('kept as', f'library/{n}')
    else: sys.exit(__doc__)
    print(f'{cmd} done in {time.time()-t0:.0f}s')
main()
