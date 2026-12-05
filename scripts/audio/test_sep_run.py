# E1 (EXPERIMENT, so laboratorio; decisao do usuario 2026-12-05): separa a MIX estereo com Demucs htdemucs (pesos locais, offline) -> lab/sep/<faixa>/{drums,bass,other,vocals}.wav
# blender -b --factory-startup --python test_sep_run.py -- [faixa ...]   (cache: nao refaz). Tempo em lab/sep/tempos.json
import os, sys, json, time
os.environ['TORCH_HOME'] = 'F:/Projetos_2/Visualizer_2027/lab/torch'; os.environ['HF_HOME'] = 'F:/Projetos_2/Visualizer_2027/lab/hf'; os.environ['HF_HUB_OFFLINE'] = '1'
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa, torch, soundfile as sf
from test_sep_common import ORDER, mix_path, SEP, SR
from demucs.pretrained import get_model
from demucs.apply import apply_model
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; names = a or ORDER
model = get_model('hf://htdemucs') if False else get_model('htdemucs'); model.eval()
tj = SEP + '/tempos.json'; T = json.load(open(tj)) if os.path.exists(tj) else {}
for nm in names:
    d = f'{SEP}/{nm}'
    if all(os.path.exists(f'{d}/{s}.wav') for s in model.sources): print(nm, 'cache', flush=True); continue
    os.makedirs(d, exist_ok=True)
    x = librosa.load(mix_path(nm), sr=SR, mono=False)[0]; x = x if x.ndim == 2 else np.vstack([x, x]); dur = x.shape[1] / SR
    t0 = time.time(); c0 = time.process_time()
    wav = torch.from_numpy(x.astype(np.float32))[None]; ref = wav.mean(1, keepdim=True); m, s = ref.mean(), ref.std()
    with torch.no_grad(): out = apply_model(model, (wav - m) / s, device='cpu', split=True, overlap=0.25, progress=False)[0] * s + m
    for i, src in enumerate(model.sources): sf.write(f'{d}/{src}.wav', out[i].numpy().T, SR, subtype='FLOAT')
    T[nm] = dict(dur_s=round(dur, 1), wall_s=round(time.time() - t0, 1), cpu_s=round(time.process_time() - c0, 1), threads=torch.get_num_threads())
    T[nm]['cpu_s_por_min_audio'] = round(T[nm]['cpu_s'] / (dur / 60), 1); T[nm]['wall_s_por_min_audio'] = round(T[nm]['wall_s'] / (dur / 60), 1)
    print(nm, json.dumps(T[nm]), flush=True); json.dump(T, open(tj, 'w'), indent=1)
