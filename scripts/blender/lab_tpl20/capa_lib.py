# Sinais de TODOS os filmes (capa_*, TPL20 por job_anim e ico_tunel por job_t1, desde 23/12): a classe Signals do motor, com a batida pela GRADE e a grade conferida. EXPERIMENT, 2026-12-22 (Zentraw E114/E118).
# Reaproveita lab_t1_tunel/t1_signals.py e t1_params.py sem copiar. Nao importa bpy.
# Por que a grade: kick/caixa/hat vinham dos detectores individuais; no trecho medido da Too Sweet 27 de 50 bumbos caem fora da batida
#   (Zentraw plano 18 par. 16.3). O ico_tunel aprovado ja usa a grade, com os detectores em ganho 0 (t1_params 'react').
import importlib.util, json, math, os
import numpy as np
import capa_cortes as CC
AQUI = os.path.dirname(os.path.abspath(__file__))
T1 = os.path.join(os.path.dirname(AQUI), 'lab_t1_tunel')
SUFIXO = '.full.v02.json'
# TUDO o que o Audio Analyser (scripts/audio/analyser) entrega e a cena pode usar, alem dos 7 canais basicos. Dono da Zentraw, 22/12: "Ele e o nosso
# motor de audio". Voz, melodia e baixo como curvas de atividade sao CANON (12-07). Mesmas fontes das 14 reacoes do ANIM1 (t1_params 'react').
EXTRAS = ('tempo1', 'frase', 'secao', 'energia', 'sub', 'grave', 'medio_baixo', 'medio', 'medio_alto', 'agudo', 'voz', 'melodia', 'melodia_cor', 'acorde', 'baixo_nota')


def _mod(nome):
    sp = importlib.util.spec_from_file_location('capa_' + nome, os.path.join(T1, nome + '.py'))
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


TS, TP = _mod('t1_signals'), _mod('t1_params')


def _ataque(j, nome, ts):
    """Quanto a curva sobe em volta de cada tempo."""
    f, v = TS._curve(j, nome)
    if v is None or not len(ts):
        return np.zeros(len(ts))
    v = np.asarray(v, float); o = np.maximum(0, v[2:] - v[:-2])
    return np.array([o[max(0, int((x - 0.05) * f) - 1):max(1, int((x + 0.05) * f) + 1)].max(initial=0) for x in ts])


def peso_das_batidas(j, b):
    """(forca 0..1, cauda em s) de cada batida, tiradas da musica: o bumbo cai sempre no mesmo lugar, mas nunca soa duas vezes igual (dono, 24/12: "se repete como
    um loop"). Forca = ataque do grave e o que toca junto com ele, na altura em que a musica esta; cauda = quanto o grave se sustenta depois do golpe."""
    b = np.asarray(b, float)
    if not len(b): return b, b

    def media(nome, de, ate):
        f, v = TS._curve(j, nome)
        if v is None: return np.zeros(len(b))
        return np.array([v[max(0, int((x + de) * f)):max(0, int((x + ate) * f)) + 1].mean() if 0 <= int((x + ate) * f) and int((x + de) * f) < len(v) else 0.0 for x in b])
    n = lambda x: x / np.percentile(x, 90) if np.percentile(x, 90) > 1e-6 else np.zeros(len(b))
    grave, junto = n(_ataque(j, 'sub', b) + _ataque(j, 'bass', b)), n(sum(_ataque(j, k, b) for k in ('low_mid', 'mid', 'high_mid', 'high')))
    altura = n(media('energy', 0, 0.30))
    if not (grave.any() or junto.any()): return np.full(len(b), 0.8), np.full(len(b), 0.14)      # analise sem curvas: pulso parado no meio
    f = np.clip(0.45 * np.minimum(grave, 1.2) + 0.55 * np.minimum(junto, 1.2), 0, 1.1) ** 1.6 * (0.3 + 0.7 * np.minimum(altura, 1.1))
    pico = media('bass', 0, 0.10); segue = np.where(pico > 0.02, media('bass', 0.14, 0.34) / np.maximum(pico, 0.02), 0.5)
    return np.clip(f, 0.03, 1), 0.09 + 0.12 * np.clip(segue, 0, 1)


def confere_grade(j):
    """O rastreador pode travar no contratempo (Freaky 1, do drop em diante: meia batida). Por secao: se subgrave, grave e medios batem JUNTOS mais
    forte no meio da batida, a grade anda meia batida, para o lado em que o volume salta. Devolve (analise corrigida, trechos corrigidos).
    ORIGEM: Zentraw_2027/labs/artstudio-spike/scripts/ponte/procedural/sinais.py (21/12; plano 18 par. 20.5b)."""
    tp = j.get('tempo') or {}
    b, secs = np.array([float(x) for x in tp.get('beats_s') or []]), (j.get('music') or {}).get('sections') or []
    if len(b) < 16 or not secs:
        return j, []
    meio, passo, trechos, ligado, anda = (b[:-1] + b[1:]) / 2, 60.0 / float(tp['bpm']), [], False, 0.0
    fe, en = TS._curve(j, 'energy')
    for s in secs:
        a, z = float(s['t0']), float(s['t1'])
        m = (b[:-1] >= a - 0.06) & (b[:-1] < z - 0.06)
        if m.sum() >= 12:
            r = {n: float((_ataque(j, n, meio[m]).mean() + 0.01) / (_ataque(j, n, b[:-1][m]).mean() + 0.01)) for n in ('sub', 'bass', 'mid')}
            pontos = math.log(r['sub']) + math.log(r['bass']) + 2 * math.log(r['mid'])
            novo = pontos > (-1.2 if ligado else 1.4) and (ligado or min(r.values()) > 1.1)
            if novo and not ligado:
                vol = lambda x: float(en[int(max(0, x) * fe):int((x + 0.15) * fe) + 1].mean() - en[int(max(0, x - 0.17) * fe):int(max(0.02, x - 0.02) * fe) + 1].mean())
                anda = -passo / 2 if vol(a - passo / 2) >= vol(a + passo / 2) else passo / 2
            ligado = novo
        if ligado:
            trechos.append((a - 0.06, z - 0.06, anda))
    if not trechos:
        return j, []
    if trechos[-1][1] > b[-1] - passo:
        trechos[-1] = (trechos[-1][0], 1e9, trechos[-1][2])
    vai = lambda x: float(x) + next((d for a, z, d in trechos if a <= float(x) < z), 0.0)
    n = dict(j, tempo=dict(tp), events=dict(j.get('events') or {}), music=dict(j['music']))
    for k in ('beats_s', 'downbeats_s'):
        n['tempo'][k] = sorted(vai(x) for x in tp.get(k) or [])
    for k in ('downbeat', 'phrase_4', 'phrase_8', 'phrase_16'):
        if n['events'].get(k):
            n['events'][k] = [dict(e, t=vai(e['t'])) if isinstance(e, dict) else vai(e) for e in n['events'][k]]
    n['music']['sections'] = [dict(s, t0=vai(s['t0']), t1=vai(s['t1'])) for s in secs]
    return n, trechos


MIN_CAIXA = 8         # menos batidas de snare que isso na musica inteira: nao ha camada 1 confiavel, fica a grade (tempos 2 e 4)


def ouve(audio, analise, pasta_job):
    """Dono, 05/12 e 22/12: o bumbo acerta a grade e o snare/clap e achado pela frequencia E pela posicao. Devolve (analise a usar, [(t, forca)] da caixa, relato).
    Guarda o resultado em pasta_job/analise_grade: previa e final do mesmo job nao ouvem a musica de novo."""
    import capa_batida as CB, capa_caixa as CX
    pasta = os.path.join(pasta_job, 'analise_grade'); os.makedirs(pasta, exist_ok=True)
    nome = os.path.basename(analise); guarda = os.path.join(pasta, nome[:-len(SUFIXO)] + '.ouvido.json')
    marca = [os.path.getsize(audio), int(os.path.getmtime(audio)), os.path.getsize(analise), int(os.path.getmtime(analise))]
    if os.path.exists(guarda):
        g = json.load(open(guarda, encoding='utf-8'))
        if g['marca'] == marca and os.path.exists(g['usar']): return g['usar'], g['caixa'], g['relato']
    ks = CB.bumbos(audio); usar, relato = CB.prepara(audio, analise, os.path.join(pasta, nome), ks)
    import librosa
    x, sr = librosa.load(audio, sr=44100, mono=True)
    c = CX.caixa(x, sr, json.load(open(usar, encoding='utf-8'))['tempo']['beats_s'], ks); cx = [[float(a), float(b)] for a, b in zip(c['t'], c['forca'])]
    json.dump(dict(marca=marca, usar=usar, caixa=cx, bumbos=ks, relato=relato), open(guarda, 'w', encoding='utf-8'))
    return usar, cx, relato


def sinais(analise, pasta_job, fps, t0, nf, preroll=3.0, audio=None):
    """analise = caminho do <slug>.full.v02.json. Devolve (canais do AUDIO_BANDS, Signals, trechos corrigidos).
    audio = a musica: com ela a grade e o canal 'caixa' saem do que foi ouvido (ver ouve); sem ela, como antes.
    Se a grade foi corrigida, a analise corrigida vai para pasta_job; o arquivo original nunca muda."""
    orig, cx, relato = analise, [], dict(modo='nada', mudou=0)
    if audio: analise, cx, relato = ouve(audio, analise, pasta_job)
    pasta, nome = os.path.split(os.path.abspath(analise)); j, trechos = json.load(open(analise, encoding='utf-8')), []
    # a conferencia pelo volume so vale sem bumbo claro: em montagens com gabarito ela estraga grade certa (14 -> 12 de 36 e 7 -> 5 de 14)
    if relato['modo'] == 'nada': j, trechos = confere_grade(j)
    if trechos:
        pasta = os.path.join(pasta_job, 'analise_grade'); os.makedirs(pasta, exist_ok=True)
        json.dump(j, open(os.path.join(pasta, nome), 'w', encoding='utf-8'))
    P = dict(TP.PARAMS, tempo_overlay_dir=None) if trechos or analise != orig else TP.PARAMS
    S = TS.Signals(pasta, nome[:-len(SUFIXO)], P, fps=fps, t0=t0, nf=nf, preroll=preroll)
    T = S.clip(S.times)
    imp = np.zeros_like(T)
    # sem secao 'drop' (5 das 12 analises de lab/export), o clarao cai na revelacao que os cortes escolheram: a cena nunca fica sem o momento
    for t in sorted(set(S.drop_starts) | {t0 + x for x in CC.revelacoes(CC.musica(S, t0, fps, nf))}):
        m = T >= t; imp[m] = np.maximum(imp[m], np.exp(-(T[m] - t) / 0.7))
    c = lambda x: np.clip(S.clip(x), 0, 1).astype(np.float32)
    TT, env = S.times, TP.PARAMS['env']
    caixa = TS.env_from_events([(t, f) for t, f in cx], TT, *env['backbeat']) if len(cx) >= MIN_CAIXA else S.backbeat
    S.ouvido, S.caixa_env = dict(relato, caixa=len(cx)), caixa
    colcheia = TS.env_from_events([(t, 1.0) for t in S.grid8], TT, 0.010, 0.11, 0.0)        # como no ANIM1: colcheia da grade x energia aguda
    acorde = TS.env_from_events(S.chord_ev, TT, *env['phrase'])
    cor = np.where(S.chroma.max(axis=1) > 1e-6, S.chroma.argmax(axis=1), 0) / 11.0          # classe de altura dominante da melodia
    extras = dict(tempo1=c(S.down), frase=c(S.phrase), secao=c(S.gain), energia=c(S.band['energy']), sub=c(S.band['sub']), grave=c(S.band['bass']),
                  medio_baixo=c(S.band['low_mid']), medio=c(S.band['mid']), medio_alto=c(S.band['high_mid']), agudo=c(S.band['high']),
                  voz=c(S.vocal), melodia=c(S.lead), melodia_cor=c(cor), acorde=c(acorde), baixo_nota=c(S.bass_pc))
    return dict(extras, kick=c(S.beat), caixa=c(caixa), hat=c(colcheia * S.band['high']), baixo=c(S.bass), drop=imp.astype(np.float32),
                base=(0.55 + 0.45 * S.clip(S.in_drop)).astype(np.float32), onda=np.clip(S.clip(S.bar_phase), 0, 0.999).astype(np.float32)), S, trechos
