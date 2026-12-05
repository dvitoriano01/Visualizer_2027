# PERF1 (EXPERIMENT 2026-12-05): perfil da exportacao completa (export.export_full) numa faixa de ~4 min. SO MEDICAO: nenhum codigo do analisador e alterado
# (wrappers de monkeypatch vivem apenas neste script). Fase 1 = cronometro por etapa + contagem/parametros de STFT/resample/HPSS/CQT; fase 2 = cProfile.
# blender -b --factory-startup --python scripts/audio/test_perf_export.py -- [audio] [--noprof] [--out=lab/fe2/p1/] [--nocrop]
# Saidas (locais, lab/perf1/ ou --out): perf_stages.json, perf_calls.json, cprofile_top.txt, export.json (FE2: o JSON exportado, para diff entre passos)
# --nocrop (FE2): frontend.CROP = False (HPSS no espectro inteiro, como antes do FE2)
import sys, os, json, time, cProfile, pstats, io, collections
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa, librosa.decompose, librosa.effects, librosa.feature
from analyser import export, music, onsets, pipeline, tempo, structure, notes, vocal, bass, stereo, dsp, frontend
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ROOT = 'F:/Projetos_2/Visualizer_2027/'; OUT = ([ROOT + a[6:] for a in A if a.startswith('--out=')] or [ROOT + 'lab/perf1/'])[0]; os.makedirs(OUT, exist_ok=True)
if '--nocrop' in A: frontend.CROP = False
F = ([a for a in A if not a.startswith('--')] or [ROOT + 'reference/Audio Reference/Musicas/The B-52S - Private Idaho (Remix ).mp3'])[0]

STACK = []; STAGES = collections.OrderedDict(); CALLS = []; PRIM = collections.defaultdict(lambda: [0, 0.0])   # nome -> [n, s] (inclusivo)

def stage(mod, name, label):
    """Envolve mod.name: acumula tempo inclusivo e exclusivo (sem filhos) por etapa e o 'dono' (etapa mais interna) das chamadas primitivas."""
    f0 = getattr(mod, name)
    def w(*a, **k):
        t = time.perf_counter(); STACK.append([label, 0.0]); r = f0(*a, **k); dt = time.perf_counter() - t; me = STACK.pop()
        s = STAGES.setdefault(label, dict(n=0, incl=0.0, excl=0.0)); s['n'] += 1; s['incl'] += dt; s['excl'] += dt - me[1]
        if STACK: STACK[-1][1] += dt
        return r
    setattr(mod, name, w)

def prim(mod, name, label, desc):
    """Envolve uma primitiva (stft/resample/hpss/cqt...): grava (dono, parametros, tempo)."""
    f0 = getattr(mod, name)
    def w(*a, **k):
        t = time.perf_counter(); r = f0(*a, **k); dt = time.perf_counter() - t
        CALLS.append(dict(prim=label, owner=STACK[-1][0] if STACK else '-', t=round(dt, 4), **desc(a, k))); P = PRIM[label]; P[0] += 1; P[1] += dt; return r
    setattr(mod, name, w)

shp = lambda v: list(np.shape(v))
def d_stft(a, k): y = a[0] if a else k['y']; return dict(shape=shp(y), n_fft=k.get('n_fft', 2048), hop=k.get('hop_length', (k.get('n_fft', 2048)) // 4))
def d_istft(a, k): return dict(shape=shp(a[0]), hop=k.get('hop_length'))
def d_res(a, k): y = a[0] if a else k['y']; return dict(shape=shp(y), orig=k.get('orig_sr'), target=k.get('target_sr'))
def d_hpss(a, k): return dict(shape=shp(a[0]), kernel=k.get('kernel_size', 31), margin=k.get('margin', 1.0), mask=k.get('mask', False))
def d_cqt(a, k): y = a[0] if a else k['y']; return dict(shape=shp(y), sr=k.get('sr'), hop=k.get('hop_length'), fmin=str(k.get('fmin')), n_bins=k.get('n_bins', k.get('n_octaves')))
def d_harm(a, k): y = a[0] if a else k['y']; return dict(shape=shp(y), margin=k.get('margin', 1.0))
def d_smag(a, k): return dict(shape=shp(a[0]), n_fft=a[2], hop=a[3])
def d_bp(a, k): return dict(shape=shp(a[0]))

def instrument():
    prim(librosa, 'stft', 'STFT(librosa)', d_stft); prim(librosa, 'istft', 'ISTFT', d_istft); prim(librosa, 'resample', 'RESAMPLE', d_res)
    prim(librosa.decompose, 'hpss', 'HPSS(spec)', d_hpss); prim(frontend, 'hpss', 'HPSS(frontend.hpss, mediana rapida)', d_hpss); prim(librosa, 'cqt', 'CQT', d_cqt); prim(librosa.feature, 'chroma_cqt', 'CHROMA_CQT(inclui CQT interna)', d_cqt)
    prim(librosa.effects, 'harmonic', 'EFFECTS.HARMONIC(stft+hpss+istft internos)', d_harm)
    for m in (onsets, tempo): prim(m, 'stft_mag', 'STFT(numpy,dsp.stft_mag)', d_smag)
    prim(notes, 'bp_posteriors', 'BASICPITCH.bp_posteriors', d_bp)
    for m, n, l in [(export, '_spec', 'export._spec(STFT 2048)'), (onsets, 'curves', 'export>onsets.curves (envs bateria)'), (pipeline, 'analyse', 'pipeline.analyse (bateria/eventos)'),
                    (tempo, 'track', 'tempo.track'), (structure, 'analyse_structure', 'structure.analyse_structure'), (structure, 'beat_features', 'structure.beat_features'),
                    (notes, 'transcribe_bass', 'notes.transcribe_bass'), (music, 'leads_chroma', 'music.leads_chroma'), (music, 'analyse_music', 'music.analyse_music'),
                    (vocal, '_lean', 'vocal._lean'), (vocal, 'vocal_activity', 'vocal.vocal_activity'), (vocal, 'lead_activity', 'vocal.lead_activity'),
                    (bass, 'bass_activity', 'bass.bass_activity'), (export, '_stereo', 'export._stereo(stereo.pan_curves)'), (export, '_lead_side', 'export._lead_side'),
                    (music, 'analyse_v02', 'music.analyse_v02')]: stage(m, n, l)
    pipeline.detect_drums = onsets.detect_drums if False else pipeline.detect_drums; stage(pipeline, 'detect_drums', 'onsets.detect_drums')

def run(x, sr, xs, P, name):
    t0 = time.perf_counter(); J = export.export_full(x, sr, P, source=dict(filename=name), x_lr=xs); return J, time.perf_counter() - t0

if __name__ == '__main__':
    xs, sr = librosa.load(F, sr=44100, mono=False); xs = xs if xs.ndim == 2 else np.vstack([xs, xs]); x = xs.mean(0); dur = len(x) / sr
    P = json.load(open(ROOT + 'assets/audio/bench/tuned6.json')); print('faixa', os.path.basename(F), 'dur %.1fs' % dur, flush=True)
    instrument(); J, el = run(x, sr, xs, P, os.path.basename(F)); print('FASE1 export_full %.1fs (%.3fx tempo real; com wrappers)' % (el, el / dur), flush=True)
    tot = STAGES['music.analyse_v02']['incl'] if 'music.analyse_v02' in STAGES else 0
    print('\n%-44s %3s %8s %8s' % ('etapa', 'n', 'incl_s', 'excl_s'))
    for k, v in sorted(STAGES.items(), key=lambda kv: -kv[1]['incl']): print('%-44s %3d %8.2f %8.2f' % (k, v['n'], v['incl'], v['excl']))
    print('\nPRIMITIVAS (chamadas, tempo inclusivo)')
    for k, v in sorted(PRIM.items(), key=lambda kv: -kv[1][1]): print('%-48s %3d %8.2f s' % (k, v[0], v[1]))
    print('\nCHAMADAS (dono | prim | tempo | params)')
    for c in CALLS: print('%-36s %-34s %6.2fs %s' % (c['owner'], c['prim'], c['t'], {k: v for k, v in c.items() if k not in ('owner', 'prim', 't')}))
    json.dump(dict(file=os.path.basename(F), dur=dur, total_s=el, stages=STAGES, prims={k: dict(n=v[0], s=v[1]) for k, v in PRIM.items()}), open(OUT + 'perf_stages.json', 'w'), indent=1)
    json.dump(CALLS, open(OUT + 'perf_calls.json', 'w'), indent=1, default=str)
    json.dump(J, open(OUT + 'export.json', 'w'), default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
    if '--noprof' not in A:
        print('\nFASE2 cProfile (rodada separada, sem wrappers de tempo ja instalados nao importa: wrappers continuam, custo pequeno)', flush=True)
        pr = cProfile.Profile(); pr.enable(); J2, el2 = run(x, sr, xs, P, os.path.basename(F)); pr.disable(); print('FASE2 %.1fs (%.3fx; com cProfile)' % (el2, el2 / dur), flush=True)
        s = io.StringIO(); ps = pstats.Stats(pr, stream=s)
        s.write('== por tempo proprio (tottime) ==\n'); ps.sort_stats('tottime').print_stats(35)
        s.write('\n== por tempo cumulativo ==\n'); ps.sort_stats('cumulative').print_stats(60)
        open(OUT + 'cprofile_top.txt', 'w').write(s.getvalue()); print(s.getvalue()[:9000])
