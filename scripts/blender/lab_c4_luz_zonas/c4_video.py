# C4 — video com audio: os canais vem da exportacao do analisador (eventos, curvas e secoes); nada fixo por musica.
# Uso: blender -b --factory-startup --python c4_video.py -- <saida.mp4> <analise.full.v02.json> <audio.wav> <t0> <seg> [ico=<pasta>] [chave=valor]
import os, sys, json, numpy as np, bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c4_luz as C
from c4_params import P, ICO, REACAO, ROOT


def canais(an, t0, n, fps):
    """-> lista de estados (um por quadro) e angulo acumulado do Ico."""
    t = t0 + np.arange(n) / fps
    ev, cv = an['events'], an['curves']
    cfps = cv['fps']

    def pulsos(nome, tau):
        out = np.zeros(n)
        for e in ev.get(nome, []):
            m = t >= e['t'] - 0.5 / fps
            if m.any():
                dt = np.clip(t[m] - e['t'], 0, None)
                out[m] = np.maximum(out[m], (0.5 + 0.5 * e.get('strength', 1.0)) * np.exp(-dt / tau))
        return out

    def curva(nome):
        a = np.asarray(cv[nome], float)
        return np.interp(t, np.arange(len(a)) / cfps, a)

    kick, caixa, hat = (pulsos(k, REACAO['tau_' + k]) for k in ('kick', 'snare', 'hat'))
    baixo, energia, medio = curva('bass_env'), curva('energy'), curva('mid')
    drop = np.zeros(n)
    base = np.clip(0.45 + 0.9 * energia, 0, 1)
    secoes = an['music']['sections']
    batida = 60.0 / an['tempo']['bpm']
    for i, s in enumerate(secoes):
        if s['label'] != 'drop' or (i and secoes[i - 1]['label'] == 'drop'):
            continue
        d = s['t0']
        dentro = (t >= d) & (t < s['t1'])
        drop[dentro] = REACAO['drop_chao'] + (1 - REACAO['drop_chao']) * np.exp(-(t[dentro] - d) / REACAO['tau_drop'])
        antes = (t >= d - batida * REACAO['apagao_batidas']) & (t < d - 0.5 / fps)     # quase apagao antes do golpe
        for c in (kick, caixa, hat, base):
            c[antes] *= REACAO['apagao_nivel']
        baixo[antes] *= REACAO['apagao_nivel']
    estados = [dict(kick=float(kick[i]), caixa=float(caixa[i]), hat=float(hat[i]), baixo=float(baixo[i]),
                    drop=float(drop[i]), base=float(base[i])) for i in range(n)]
    angulo = np.cumsum(REACAO['giro_min'] + REACAO['giro_musica'] * medio) / fps
    return estados, angulo


def junta(quadros, audio, t0, fps, saida):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = P['largura'], P['altura']
    sc.render.fps = fps
    sc.frame_start, sc.frame_end = 1, len(quadros)
    sc.view_settings.view_transform = 'Standard'
    ed = sc.sequence_editor_create()
    tiras = ed.strips if hasattr(ed, 'strips') else ed.sequences
    img = tiras.new_image('q', quadros[0], 1, 1)
    for q in quadros[1:]:
        img.elements.append(os.path.basename(q))
    tiras.new_sound('som', audio, 2, 1 - int(round(t0 * fps)))
    try:
        sc.render.image_settings.media_type = 'VIDEO'
    except Exception:
        pass
    sc.render.image_settings.file_format = 'FFMPEG'
    r = sc.render.ffmpeg
    r.format, r.codec, r.constant_rate_factor = 'MPEG4', 'H264', 'HIGH'
    r.audio_codec, r.audio_bitrate = 'AAC', 192
    sc.render.filepath = saida
    bpy.ops.render.render(animation=True)


def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    saida, analise, audio, t0, seg = a[0], a[1], a[2], float(a[3]), float(a[4])
    for kv in a[5:]:
        k, v = kv.split('=', 1)
        P[k] = type(P[k])(v) if P.get(k) is not None else v
    fps = REACAO['fps']
    n = int(round(seg * fps))
    estados, angulo = canais(json.load(open(analise, encoding='utf-8')), t0, n, fps)
    pasta = ROOT + '/lab/c4/quadros_' + os.path.splitext(os.path.basename(saida))[0]
    os.makedirs(pasta, exist_ok=True)
    rgb = C.recorta(C.carrega(P['foto']), P['largura'], P['altura'])
    cena = C.Cena(rgb)
    if not P['fuga']:
        P['fuga'] = C.fuga_auto(cena)
    sim = C.simbolo(cena)
    foto_lin = rgb ** 2.2
    ico = C.Ico(P['ico'], cena, sim) if P['ico'] else None
    quadros = []
    for i in range(n):
        pose = int(angulo[i] / 72.0 * ico.poses) if ico else 0
        q = os.path.join(pasta, 'q%04d.png' % (i + 1))
        C.salva(q, C.renderiza(cena, sim, foto_lin, estados[i], ico, pose))
        quadros.append(q)
        if i % 30 == 0:
            print('C4V quadro', i + 1, '/', n, flush=True)
    junta(quadros, audio, t0, fps, saida)
    print('C4V pronto', saida)


main()
