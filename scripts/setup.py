#!/usr/bin/env python
"""Install everything the reel studio needs, once. Safe to run again: finished parts are skipped and downloads resume.
  python setup.py            install into  <home>/reel-studio  (or $REEL_STUDIO)
  python setup.py check      only report what is present
Needs: Windows 10/11, an NVIDIA card with 8 GB or more, about 40 GB free, Google Chrome, Node.js 22+, git, uv."""
import json, os, shutil, subprocess, sys, time, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote
HERE = Path(__file__).parent; R = Path(os.environ.get('REEL_STUDIO', Path.home() / 'reel-studio')); H = 'https://huggingface.co/'
CHROME = os.environ.get('CHROME', 'C:/Program Files/Google/Chrome/Application/chrome.exe')
FILES = [  # url, place, exact size
    (H + 'leejet/Z-Image-Turbo-GGUF/resolve/main/z_image_turbo-Q4_K.gguf', 'models/zimage/z_image_turbo-Q4_K.gguf', 3864250304),
    (H + 'unsloth/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf', 'models/zimage/Qwen3-4B-Q4_K_M.gguf', 2497281312),
    (H + 'Comfy-Org/z_image_turbo/resolve/main/split_files/vae/ae.safetensors', 'models/zimage/split_files/vae/ae.safetensors', 335304388),
    (H + 'hum-ma/Wan2.2-TI2V-5B-Turbo-GGUF/resolve/main/Wan2_2-TI2V-5B-Turbo-Q5_K_M.gguf', 'models/wan/Wan2_2-TI2V-5B-Turbo-Q5_K_M.gguf', 3815414496),
    (H + 'QuantStack/Wan2.2-TI2V-5B-GGUF/resolve/main/VAE/Wan2.2_VAE.safetensors', 'models/wan/VAE/Wan2.2_VAE.safetensors', 1409400960),
    (H + 'city96/umt5-xxl-encoder-gguf/resolve/main/umt5-xxl-encoder-Q4_K_M.gguf', 'models/wan/umt5-xxl-encoder-Q4_K_M.gguf', 3655145312),
    (H + 'lightx2v/Autoencoders/resolve/main/taew2_2.safetensors', 'models/wan/taew2_2.safetensors', 22848048),
    ('https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-general-x4v3.pth', 'models/sr/realesr-general-x4v3.pth', 4885111),
    (H + 'maya-research/maya2-native/resolve/main/model-00001-of-00002.safetensors', 'models/maya2/model-00001-of-00002.safetensors', 5000017272),
    (H + 'maya-research/maya2-native/resolve/main/model-00002-of-00002.safetensors', 'models/maya2/model-00002-of-00002.safetensors', 4862496),
    *[(H + 'maya-research/maya2-native/resolve/main/' + f, 'models/maya2/' + f, None) for f in ('model.safetensors.index.json', 'maya3_config.json', 'config.json', 'LICENSE', 'voices/voices.json', 'backbone/config.json', 'backbone/generation_config.json', 'backbone/tokenizer.json', 'backbone/tokenizer_config.json')],
    (H + 'mobiuslabsgmbh/faster-whisper-large-v3-turbo/resolve/main/model.bin', 'models/whisper/model.bin', 1617884929),
    *[(H + 'mobiuslabsgmbh/faster-whisper-large-v3-turbo/resolve/main/' + f, 'models/whisper/' + f, None) for f in ('config.json', 'preprocessor_config.json', 'tokenizer.json', 'vocabulary.json')]]
SD = 'https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1288-addada6/sd-master-addada6-bin-win-cuda12-x64.zip'
MAYA, COMMIT = 'https://github.com/MayaResearch/maya2-native', 'c6b376868e268551d065c4206193e96257bef4a1'
TORCH = ['torch==2.11.0', 'torchaudio==2.11.0', '--index-url', 'https://download.pytorch.org/whl/cu128']
ENV = dict(env=['faster-whisper==1.2.1', 'ctranslate2==4.9.4', 'distillmos==0.9.1', 'librosa==0.11.0', 'soundfile==0.14.0', 'scipy==1.17.1', 'numpy==2.4.6', 'praat-parselmouth==0.4.7', 'pillow==13.0.0', 'imageio-ffmpeg'],
           envm=['transformers==5.6.2', 'tokenizers==0.22.2', 'speechbrain==1.1.2', 'huggingface-hub==1.33.0', 'safetensors==0.8.0', 'soundfile==0.14.0', 'scipy==1.17.1', 'numpy==2.4.6', 'pyyaml==6.0.5', 'sentencepiece==0.2.3'])
NOISE = '''"""Plain-torch stand-in for the Triton noise kernel, which is not available on Windows: Exp(1) noise per row from (seed, counter)."""
import torch
def row_exponential(B,V,seeds,ctrs,level=0):
    out=[]
    for s,c in zip(seeds.tolist(),ctrs.tolist()):
        g=torch.Generator(device=seeds.device).manual_seed((int(s)*1000003+int(c)*32+level)%(2**63-1))
        out.append(torch.empty(V,device=seeds.device,dtype=torch.float32).exponential_(1,generator=g))
    return torch.stack(out)
'''
def say(*a): print(*a, flush=True)
def ok(p, size): return p.exists() and (p.stat().st_size == size if size else p.stat().st_size > 0)
def sh(*a, **k):
    if subprocess.run([str(x) for x in a], **k).returncode: sys.exit('failed: ' + ' '.join(map(str, a))[:200] + '\nRun this again: finished parts are kept.')
def fetch(u, p, size=None):
    p.parent.mkdir(parents=True, exist_ok=True)
    for i in range(8):  # curl rather than a Python client: it resumes and needs almost no memory
        if ok(p, size): return True
        if size and p.exists() and p.stat().st_size > size: p.unlink()
        subprocess.run(['curl', '-sL', '--fail', '-C', '-', '--retry', '3', '--retry-delay', '2', '-o', str(p), u])
        if not size and p.exists(): return True
        time.sleep(1)
    return ok(p, size)
def uv():
    u = shutil.which('uv')
    if not u:
        c = list((Path.home() / 'AppData/Local/Microsoft/WinGet/Packages').glob('astral-sh.uv*/uv.exe')); u = str(c[0]) if c else None
    return u
def report():
    n = shutil.which('node'); v = subprocess.run([n, '--version'], capture_output=True, text=True).stdout.strip() if n else ''
    g = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader,nounits'], capture_output=True, text=True).stdout.strip() if shutil.which('nvidia-smi') else ''
    L = [('NVIDIA card with 8 GB or more', bool(g) and int(g.splitlines()[0].split(',')[-1]) >= 7900, g or 'none found'), ('Node.js 22 or newer', bool(v) and int(v[1:].split('.')[0]) >= 22, v or 'winget install OpenJS.NodeJS.LTS'),
         ('Google Chrome', Path(CHROME).exists(), CHROME if Path(CHROME).exists() else 'winget install Google.Chrome  (or set CHROME to its path)'), ('git', bool(shutil.which('git')), 'winget install Git.Git'), ('uv', bool(uv()), 'winget install astral-sh.uv'), ('curl', bool(shutil.which('curl')), 'part of Windows 10 and 11')]
    for n_, good, x in L: say(('  ok   ' if good else '  MISSING ') + n_ + ('' if good and n_ in ('git', 'uv', 'curl') else f': {x}'))
    return all(g for _, g, _ in L)
def main():
    say('Reel studio:', R); good = report(); miss = [f for f in FILES if not ok(R / f[1], f[2])]; gb = sum(f[2] or 0 for f in miss) / 1e9
    parts = {'Python environments': all((R / e / 'Scripts/python.exe').exists() for e in ENV), 'picture and video engine': (R / 'bin/sd/sd-cli.exe').exists(), 'ffmpeg': (R / 'bin/ffmpeg.exe').exists(), 'voice code': (R / 'maya2-src/serve/torch_noise.py').exists(), 'instrument samples': (R / 'smp/bank.json').exists(), f'AI models ({len(FILES)-len(miss)}/{len(FILES)} files, {gb:.1f} GB to go)': not miss}
    for k, v in parts.items(): say(('  ok   ' if v else '  to do ') + k)
    if len(sys.argv) > 1 and sys.argv[1] == 'check': return
    if not good: sys.exit('\nInstall the missing programs above, open a new terminal and run this again.')
    free = shutil.disk_usage(R.anchor).free / 1e9
    if free < gb + 12: sys.exit(f'\nOnly {free:.0f} GB free; about {gb+12:.0f} GB needed.')
    for d in ('models', 'bin', 'projects', 'library', 'smp'): (R / d).mkdir(parents=True, exist_ok=True)
    e = {**os.environ, 'UV_PYTHON_INSTALL_DIR': str(R / 'py'), 'UV_LINK_MODE': 'copy'}
    for n, pk in ENV.items():
        if (R / n / 'ready').exists(): continue
        say(f'\nPython environment {n} (a few GB)...'); sh(uv(), 'venv', '--allow-existing', '--python', '3.11', R / n, env=e); py = R / n / 'Scripts/python.exe'; sh(uv(), 'pip', 'install', '--python', py, *TORCH, env=e); sh(uv(), 'pip', 'install', '--python', py, *pk, env=e); (R / n / 'ready').write_text('ok')
    if not (R / 'bin/ffmpeg.exe').exists(): f = subprocess.run([str(R / 'env/Scripts/python.exe'), '-c', 'import imageio_ffmpeg as f;print(f.get_ffmpeg_exe())'], capture_output=True, text=True).stdout.strip(); shutil.copy(f, R / 'bin/ffmpeg.exe')
    if not (R / 'bin/sd/sd-cli.exe').exists():
        say('\nPicture and video engine (450 MB)...'); z = R / 'bin/sd.zip'
        if not fetch(SD, z, 450317594): sys.exit('download failed, run again')
        zipfile.ZipFile(z).extractall(R / 'bin/sd'); z.unlink()
    m = R / 'maya2-src'
    if not (m / 'serve/torch_noise.py').exists():
        say('\nVoice code...')
        if not m.exists(): sh('git', 'clone', '-q', MAYA, m)
        sh('git', '-C', m, 'checkout', '-q', COMMIT); f = m / 'maya3/engine.py'; s = f.read_text(encoding='utf8')  # two edits let it run without Linux-only kernels
        for a, b in (('attention="triton", use_graphs=cfg.use_graphs', 'attention="gather", use_graphs=cfg.use_graphs'), ('from serve.fast_depth_kernels import row_exponential', 'from serve.torch_noise import row_exponential')):
            if a not in s and b not in s: sys.exit('the voice code has changed: ' + a)
            s = s.replace(a, b)
        f.write_text(s, encoding='utf8'); (m / 'serve/torch_noise.py').write_text(NOISE)
    if not (R / 'smp/bank.json').exists():
        say('\nInstrument samples (290 MB)...'); L = json.load(open(HERE.parent / 'assets/samples.json'))
        with ThreadPoolExecutor(8) as ex: r = list(ex.map(lambda p: fetch('https://raw.githubusercontent.com/sgossner/VSCO-2-CE/master/' + quote(p), R / 'smp' / p.replace('/', '__').replace(' ', '_')), L))
        if not all(r): sys.exit(f'{r.count(False)} samples failed, run again')
        shutil.copy(HERE.parent / 'assets/bank.json', R / 'smp/bank.json')
    if miss:
        say(f'\nAI models: {gb:.1f} GB. This is the long part; it resumes if interrupted.')
        def one(f):
            t = time.time(); g_ = fetch(f[0], R / f[1], f[2]); say(('  done ' if g_ else '  FAILED ') + f[1], f'{time.time()-t:.0f}s'); return g_
        with ThreadPoolExecutor(3) as ex:
            if not all(ex.map(one, miss)): sys.exit('some files failed, run again to resume')
    if not (R / 'hf/ready').exists():
        say('\nVoice codec...'); sh(R / 'envm/Scripts/python.exe', '-c', "from huggingface_hub import snapshot_download as d;d('kyutai/mimi',allow_patterns=['config.json','model.safetensors','preprocessor_config.json']);d('speechbrain/spkrec-ecapa-voxceleb',allow_patterns=['embedding_model.ckpt','hyperparams.yaml'])", env={**os.environ, 'HF_HOME': str(R / 'hf'), 'HF_HUB_DISABLE_SYMLINKS_WARNING': '1'}); (R / 'hf/ready').write_text('ok')
    if not (R / 'brand.json').exists(): (R / 'brand.json').write_text('{"handle": ""}')
    if not (R / 'library/index.json').exists(): (R / 'library/index.json').write_text('[]')
    say(f'\nReady. Put your channel name in {R / "brand.json"} (for example {{"handle": "@yourchannel"}}), then ask Claude Code for a reel.')
main()
