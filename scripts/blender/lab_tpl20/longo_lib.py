# Video LONGO (mais de 60 s, ate DUR_MAX_S) em SEGMENTOS, sem bpy (o motor passa as funcoes que renderizam e codificam).
# Por que: os PNGs de 5 min em 1080p passam de 20 GB; aqui so existem os quadros de UM segmento por vez. Cada segmento vira um mp4 so de
# video, o audio do clipe inteiro e codificado uma vez e mp4_concat junta tudo sem reencodar. Interrompido, o job retoma do que falta.
#   <saida.pasta>/segmentos/  segmentos.json, seg_000.mp4..., audio.mp4, quadros/ (segmento atual), amostras/ (folha/miniaturas)
import os, json, shutil, time
import faixas_lib as FX
import mp4_concat as C

DUR_CURTA_S = 60.0                  # limite dos contratos v0.1-v0.3 (caminho antigo, um unico encode)
DUR_MAX_S = 360.0                   # limite do v0.4 (proposta)
SEGMENTO_S = 15.0                   # quadros em disco de uma vez (1080p30: ~1,7 GB no pior caso estimado)
CORTE_MAX_S = 20.0                  # ico_tunel longo: a camera anda desde o ultimo corte; sem corte ela sairia do tunel
TIMEOUT_POR_QUADRO_S = 60.0         # teto interno cresce com o numero de quadros
# estimativas de disco (folgadas de proposito; nao medidas em 1080p)
PNG_BYTES_POR_PIXEL = 1.8
VIDEO_MBPS = 12.0
RESERVA_BYTES = 500 * 2 ** 20
ARQ_ESTADO = 'segmentos.json'


def eh_longo(nf, fps, env_seg=None):
    """Caminho segmentado: clipe acima de 60 s, ou forcado por ZENTRAW_SEGMENTO_S (teste curto)."""
    return bool(env_seg) or nf > int(round(DUR_CURTA_S * fps))


def seg_quadros(fps, env_seg=None):
    s = float(env_seg) if env_seg else SEGMENTO_S
    return max(1, int(round(s * fps)))


def segmentos(nf, seg_nf):
    """[(ini, fim)] (quadros 1..nf, inclusive)."""
    return [(a, min(nf, a + seg_nf - 1)) for a in range(1, nf + 1, seg_nf)]


def limite_tempo(padrao_s, nf):
    return max(float(padrao_s), nf * TIMEOUT_POR_QUADRO_S)


def bytes_video(nf, fps):
    return int(VIDEO_MBPS * 1e6 / 8 * nf / fps)


def disco_necessario(quadros_seg, restam_video, total, fps, w, h):
    """Bytes livres necessarios: PNGs do segmento + mp4 que falta gerar + o mp4 final (copia dos segmentos) + reserva."""
    return int(quadros_seg * w * h * PNG_BYTES_POR_PIXEL) + bytes_video(restam_video, fps) + bytes_video(total, fps) + RESERVA_BYTES


def preencher_cortes(cortes, downbeats, ancoras, t0, t1, max_s=CORTE_MAX_S):
    """Devolve os cortes com acrescimos (no tempo 1) para que nenhum plano dentro de [t0, t1] passe de max_s. `ancoras` = outros limites de
    plano (drops). Sem tempo 1 no vao (silencio), corta a cada max_s."""
    out = list(cortes)
    marcos = sorted({t0, t1} | {t for t in list(cortes) + list(ancoras) if t0 < t < t1})
    for a, b in zip(marcos, marcos[1:]):
        ult = a
        while b - ult > max_s:
            cand = [d for d in downbeats if ult + max_s / 2 <= d <= ult + max_s and d < b - 1.5]
            ult = cand[-1] if cand else ult + max_s
            out.append(ult)
    return sorted(set(out))


def le_estado(pasta):
    try:
        with open(os.path.join(pasta, ARQ_ESTADO), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def grava_estado(pasta, est):
    tmp = os.path.join(pasta, ARQ_ESTADO + '.tmp')
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(est, f, indent=1)
    os.replace(tmp, os.path.join(pasta, ARQ_ESTADO))


def nome_seg(k):
    return 'seg_%03d.mp4' % k


def seg_pronto(caminho, nf_seg):
    """O mp4 do segmento existe, abre e tem exatamente nf_seg quadros."""
    if not os.path.isfile(caminho):
        return False
    try:
        f = C.le_faixa(caminho, 'vide')
    except Exception:
        return False
    return bool(f) and len(f['tams']) == nf_seg


def amostras_folha(nf):
    """Os mesmos quadros da folha do render curto."""
    return sorted(set(max(1, min(nf, int(round(nf * u)))) for u in (0.05, 0.25, 0.45, 0.6, 0.75, 0.95)))


def renderizar(pasta, saida_mp4, nf, fps, w, h, seg_nf, assinatura, com_audio, quadro, codifica_video, codifica_audio,
               progresso=lambda f, t: None, log=lambda m, n='info': None, checa=lambda onde: None, livre=None, manter=False):
    """quadro(q, caminho) -> bool glitch ligado | codifica_video(pasta_quadros, ini, n, saida) | codifica_audio(saida).
    -> dict(video, amostras, render_s, encode_s, segmentos, reaproveitados_seg, glitch_quadros, por_quadro_s, dir). RuntimeError se faltar disco."""
    base = os.path.join(pasta, 'segmentos').replace('\\', '/')
    qdir, adir = base + '/quadros', base + '/amostras'
    livre = livre or (lambda: shutil.disk_usage(pasta).free)
    est = le_estado(base)
    if est and (est.get('assinatura') != assinatura or est.get('seg_nf') != seg_nf):
        log('video longo: o pedido mudou desde a ultima tentativa, segmentos antigos descartados', 'warn')
        shutil.rmtree(base, ignore_errors=True)
        est = None
    est = est or dict(assinatura=assinatura, nf=nf, fps=fps, seg_nf=seg_nf, segmentos={})
    os.makedirs(qdir, exist_ok=True); os.makedirs(adir, exist_ok=True)
    grava_estado(base, est)
    lista = segmentos(nf, seg_nf)
    amostras = amostras_folha(nf)
    prontos = {k for k, (a, b) in enumerate(lista) if str(k) in est['segmentos'] and seg_pronto(base + '/' + nome_seg(k), b - a + 1)
               and all(os.path.isfile(adir + '/' + FX.nome_quadro(q)) for q in amostras if a <= q <= b)}
    feitos = sum(lista[k][1] - lista[k][0] + 1 for k in prontos)
    if prontos:
        log('video longo: %d de %d segmentos ja prontos' % (len(prontos), len(lista)))
    progresso(feitos, nf)
    enc_s, tempos = 0.0, []
    for k, (a, b) in enumerate(lista):
        if k in prontos:
            continue
        n = b - a + 1
        ja = set(FX.quadros_prontos(qdir, a, b, w, h))
        falta = disco_necessario(n - len(ja), nf - feitos, nf, fps, w, h)
        tem = livre()
        if tem < falta:
            raise RuntimeError('disco insuficiente: faltam ~%.1f GB livres para o segmento %d de %d (ha %.1f GB)' % (falta / 1e9, k + 1, len(lista), tem / 1e9))
        feitos += len(ja)
        render_s, glitch = 0.0, int((est.get('parcial') or {}).get('glitch', 0)) if ja and (est.get('parcial') or {}).get('k') == k else 0
        for q in range(a, b + 1):
            if q in ja:
                continue
            checa('render')
            final = os.path.join(qdir, FX.nome_quadro(q))
            parcial = final[:-4] + '.parcial.png'
            t = time.perf_counter()
            glitch += 1 if quadro(q, parcial.replace('\\', '/')) else 0
            os.replace(parcial, final)
            dt = time.perf_counter() - t; render_s += dt
            if len(tempos) < 5000:
                tempos.append(dt)
            feitos += 1
            est['parcial'] = dict(k=k, glitch=glitch); grava_estado(base, est)
            progresso(feitos, nf)
        for q in amostras:
            if a <= q <= b:
                shutil.copyfile(os.path.join(qdir, FX.nome_quadro(q)), os.path.join(adir, FX.nome_quadro(q)))
        checa('encode')
        t = time.perf_counter()
        seg = base + '/' + nome_seg(k)
        codifica_video(qdir, a, n, seg)
        if not seg_pronto(seg, n):
            raise RuntimeError('segmento %d nao foi codificado com %d quadros' % (k + 1, n))
        dt = time.perf_counter() - t; enc_s += dt
        est['segmentos'][str(k)] = dict(ini=a, fim=b, render_s=round(render_s, 2), encode_s=round(dt, 2), bytes=os.path.getsize(seg), glitch=glitch)
        est.pop('parcial', None); grava_estado(base, est)
        if not manter:
            FX.apaga_quadros(qdir)
        else:
            guarda = base + '/frames'; os.makedirs(guarda, exist_ok=True)
            for q in range(a, b + 1):
                os.replace(os.path.join(qdir, FX.nome_quadro(q)), os.path.join(guarda, FX.nome_quadro(q)))
        log('video longo: segmento %d/%d pronto (%d quadros, render %.0fs)' % (k + 1, len(lista), n, render_s))
    checa('encode')
    t = time.perf_counter()
    audio = None
    if com_audio:
        audio = base + '/audio.mp4'
        codifica_audio(audio)
    C.junta([base + '/' + nome_seg(k) for k in range(len(lista))], audio, saida_mp4)
    enc_s += time.perf_counter() - t
    segs = [est['segmentos'][str(k)] for k in range(len(lista))]
    return dict(video=saida_mp4, amostras=[adir + '/' + FX.nome_quadro(q) for q in amostras], render_s=sum(s['render_s'] for s in segs),
                encode_s=enc_s, segmentos=segs, reaproveitados_seg=len(prontos), glitch_quadros=sum(s['glitch'] for s in segs), por_quadro_s=tempos, dir=base)
