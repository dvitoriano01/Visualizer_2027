# Testes de capa_batida e capa_caixa. Sem Blender e sem render.  "<Blender>/5.2/python/bin/python.exe" teste_ouvido.py [parte=1/4] [musicas]
# (a) batida e snare sinteticos com resposta conhecida; (b) com `musicas`: as musicas reais de reference/Audio Reference ligadas ate capa_lib.sinais.
# Numeros contra os gabaritos GT1 e GT2: docs/sessions/2026-12-22_OUVIDO_BATIDA_E_SNARE.md.
import glob, json, os, sys, tempfile
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import capa_batida as CB, capa_caixa as CX, capa_lib as CL
ok = falhas = 0
PARTE, DE = (int(x) for x in next((a[6:] for a in sys.argv if a.startswith('parte=')), '1/1').split('/'))


def confere(cond, msg):
    global ok, falhas
    if cond: ok += 1
    else: falhas += 1; print('FALHA', msg)


erro = lambda b, T: np.abs((np.asarray(b) / T + .5) % 1 - .5)
T = 60 / 128.0; n = 160; g = np.arange(n) * T; bumbo = np.r_[g[:64], g[96:]]                       # 128 BPM, 32 batidas de calmaria sem bumbo
if PARTE == 1:
    v, r = CB.acerta(g, bumbo); confere(r['mudou'] == 0 and erro(v, T).max() < .05, 'grade certa nao muda: %s' % r)
    v, r = CB.acerta(g[:-1] + T / 2, bumbo); confere(r['modo'] == 'reta' and erro(v, T).max() < .05, 'grade meia batida fora: %s' % r)
    b = np.r_[g[:70], g[70:100] + T / 2, g[100:]]; v, r = CB.acerta(b, bumbo); confere(erro(v, T).max() < .05, 'salto na calmaria: %s' % r)
    v, r = CB.acerta(g, g[::9]); confere(r['modo'] == 'nada' and len(v) == n, 'poucos bumbos nao mudam nada: %s' % r)
    rng = np.random.default_rng(1); v, r = CB.acerta(g, np.sort(rng.uniform(0, g[-1], 120))); confere(r['modo'] != 'reta' and r['mudou'] == 0, 'bumbo sem padrao: %s' % r)
    tocada = np.cumsum(T * (1 + .04 * np.sin(np.arange(n) / 9))); v, r = CB.acerta(tocada, tocada); confere(r['mudou'] == 0, 'andamento tocado e certo: %s' % r)
    # snare: clap de ruido (100 ms) nos tempos 2 e 4 por cima do bumbo, so onde ha bumbo; e o mesmo deslocado 30 ms (arrastar)
    sr = 44100; N = int((g[-1] + 1) * sr); base = rng.normal(0, .002, N)
    def soma(x, t, y): i = int(t * sr); x[i:i + len(y)] += y[:max(0, len(x) - i)]
    tt = np.arange(int(.12 * sr)) / sr; kk = .8 * np.sin(2 * np.pi * 55 * tt) * np.exp(-tt / .05); kk[:200] += rng.normal(0, .3, 200)
    for desvio, forte in ((0, .12), (.025, .12), (0, .02)):
        x = base.copy()
        for t in bumbo: soma(x, t, kk)
        for t in bumbo[1::2]: soma(x, t + desvio, forte * rng.normal(0, 1, len(tt)) * np.exp(-tt / .04))
        c = CX.caixa(x, sr, g, bumbo); certo = set(np.round(bumbo[1::2] / T).astype(int)); achou = set(np.round(np.array(c['t']) / T).astype(int))
        confere(len(certo & achou) >= .9 * len(certo) and len(achou - certo) <= 2, 'clap forca %s desvio %s: %d de %d, %d a mais' % (forte, desvio, len(certo & achou), len(certo), len(achou - certo)))
        confere(all(np.abs(g - t).min() < 1e-6 for t in c['t']), 'snare fora da grade')
        confere(not any(66 * T < t < 94 * T for t in c['t']), 'snare na calmaria sem bumbo')
    x = base.copy()
    for t in bumbo: soma(x, t, kk)
    confere(len(CX.caixa(x, sr, g, bumbo)['t']) <= 4, 'so bumbo: nao pode inventar snare')
if 'musicas' in sys.argv:
    R = os.path.normpath(os.path.join(AQUI, '../../..')); sys.path.insert(0, R + '/scripts/audio'); import run_export as RE
    fs = [f for f in sorted(glob.glob(R + '/reference/Audio Reference/*.mp3') + glob.glob(R + '/reference/Audio Reference/Musicas/*.mp3')) if os.path.exists(R + '/lab/export/' + RE.slug_of(f) + CL.SUFIXO)]
    for f in fs[PARTE - 1::DE]:
        s = RE.slug_of(f); a = R + '/lab/export/' + s + CL.SUFIXO; dur = json.load(open(a, encoding='utf-8'))['source']['duration_s']; nf = int(dur * 24); pasta = R + '/lab/capa_batida/job_' + s
        antes = open(a, 'rb').read(); ch, S, tr = CL.sinais(a, pasta, 24, 0.0, nf, audio=f)
        confere(all(len(v) == nf and np.isfinite(v).all() and v.min() >= 0 and v.max() <= 1 for v in ch.values()), s + ': canais'); confere(open(a, 'rb').read() == antes, s + ': analise original mudou')
        print('%-40s %s' % (s, S.ouvido), flush=True)
print('teste_ouvido: %d ok, %d falhas' % (ok, falhas)); sys.exit(1 if falhas else 0)
