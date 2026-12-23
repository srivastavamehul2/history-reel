"""Record every passage several times with Maya 2 (runs in envm). usage: voice_gen.py slug [seeds]"""
import os, sys, time
from common import *
sys.path.insert(0, str(STUDIO / 'maya2-src')); os.environ['HF_HOME'] = str(STUDIO / 'hf'); os.environ.setdefault('HF_HUB_OFFLINE', '1'); os.environ['USE_HUB_KERNELS'] = '0'
import soundfile as sf
from maya3 import Maya3TTS
slug = sys.argv[1]; P = proj(slug); spec = load(P / 'reel.json'); seeds = [int(x) for x in (sys.argv[2] if len(sys.argv) > 2 else '41,42,43').split(',')]
hi = {l['id']: l['hi'] for l in spec['lines']}; (P / 'voice').mkdir(exist_ok=True)
jobs = [(''.join(g), ' '.join(hi[i] for i in g), s) for g in passages(spec) for s in seeds]
todo = [j for j in jobs if not (P / 'voice' / f'{j[0]}_{j[2]}.wav').exists() or (P / 'voice' / f'{j[0]}_{j[2]}.txt').read_text(encoding='utf8') != j[1]]
if todo:
    # these settings are what make a server-class model fit 8 GB on Windows
    tts = Maya3TTS.from_pretrained(str(STUDIO / 'models' / 'maya2'), max_seats=1, capacity=1024, use_graphs=False, fuse_rope=False, fused_depth=False, max_inline_rows=8)
    for k, t, s in todo:
        a = time.time(); w = tts.generate(t, lang='hi', voice=spec.get('voice', 'Nivedita'), normalize=False, seed=s, temperature=.9)
        sf.write(P / 'voice' / f'{k}_{s}.wav', w, 24000); (P / 'voice' / f'{k}_{s}.txt').write_text(t, encoding='utf8'); print('take', k, s, f'{len(w)/24000:.1f}s in {time.time()-a:.0f}s', flush=True)
    tts.close()
print('recorded', len(jobs), 'takes')
