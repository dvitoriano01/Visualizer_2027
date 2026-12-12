# TEXTO FX nativo no Blender (experimento, frente C, 2026-12-11): texto "MIDNIGHT CITY" sobre o clipe do ico_tunel, com 3 efeitos lidos de um JSON:
#   arc       -> warp por INVERSE MAPPING no shader (nos Math sobre o UV do texto renderizado). FORMULA DO FX LAB (perfil 'pro', 2026-12-11, v2 deste arquivo;
#                Zentraw_2027/labs/fx-lab/core/warp.mjs, warpFast): orientacao (troca de eixos), H/V (nx /= max(0.2, 1-ny*h*0.4); ny /= max(0.2, 1-nx*v*0.4)),
#                b = bend*0.85; sy = ny + b*cos(clamp(nx,-1,1)*pi/2)*(1+ny*0.3); sx = nx. Perfil 'v4': forma 1-cx^2 e sem o fator (1+ny*0.3).
#                Coordenadas normalizadas [-1,1], eixos de tela (y para baixo), mapeamento INVERSO (destino -> origem): com bend>0 o centro do texto SOBE.
#                (v1 usava sy = ny - bend*(1 - nx^2) do doc 01 antigo: sinal oposto e 15% mais curva; substituida.) `bend` ligado ao kick
#                v3: tambem Arch PRO (arch), Arc Lower/Upper e Shell Lower/Upper (codigos 1 e 3-6 do warpFast); o efeito 'warp' alterna o tipo por trechos.
#   chromatic -> separacao de canais no compositor (R +d, B -d), distancia ligada ao kick
#   glitch    -> faixas horizontais deslocadas por quadro no compositor (semente fixa), disparadas pela caixa
# Nao altera CANON: reusa rodar_job.py (analise, janela, encode, faststart) e job_t1.py (cena T1) como biblioteca.
#   blender -b --factory-startup --python texto_fx.py -- spec=<json> [modo=render|bench|fidelidade]
import bpy, sys, os, json, time, math, importlib.util, shutil
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import job_params as J
_s = importlib.util.spec_from_file_location('rodar_job', os.path.join(AQUI, 'rodar_job.py'))
RJ = importlib.util.module_from_spec(_s); _s.loader.exec_module(RJ)
barra = RJ._barra

from texto_fx_lib import (SINAIS, TIPOS_WARP, warp_ponto, warp_ref_imagem, renderiza_bitmap, cadeia_warp, material_probe, material_warp, cena_texto,
                          Comp, sinal, valores_quadro, aplica)



def main():
    args = dict(a.split('=', 1) for a in sys.argv[sys.argv.index('--') + 1:] if '=' in a)
    spec = json.load(open(args['spec'], encoding='utf-8'))
    modo = args.get('modo', 'render')
    E = {e['type']: e for e in spec['efeitos']}
    base = json.load(open(os.path.join(os.path.dirname(os.path.abspath(args['spec'])), spec['base_spec']), encoding='utf-8'))
    base.update(spec.get('sobrescreve_base', {}))
    base['janela'] = spec['janela']
    out_dir = barra(spec['saida']['pasta']); os.makedirs(out_dir, exist_ok=True)
    base['saida'] = dict(pasta=out_dir, mux_audio=True)
    sp = RJ.validar(base)
    fps = sp['fps']; audio = sp['midia']['audio']
    tm = {}
    t = time.perf_counter()
    caminho, _s_an, _reus = RJ.resolver_analise(sp, out_dir)
    t0, dur, total = RJ.escolher_janela(sp, caminho, fps)
    nf = max(1, int(round(dur * fps)))
    print('TEXTOFX janela t0=%.3f dur=%.2f nf=%d' % (t0, dur, nf), flush=True)
    import job_t1
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S, _ctx, _rel = job_t1.montar(sp, os.path.dirname(caminho), os.path.basename(caminho)[:-len(J.ANALISE_SUFIXO)], audio, t0, nf, fps)
    scA = bpy.context.scene
    W = int(scA.render.resolution_x * scA.render.resolution_percentage / 100); H = int(scA.render.resolution_y * scA.render.resolution_percentage / 100)
    # ---- texto
    N = int(spec['texto'].get('bitmap_px', 1024))
    alfa, info_bmp, img = renderiza_bitmap(spec['texto'], N, out_dir + '/texto_bitmap.png')
    # warps: efeito 'arc' (um tipo, compat.) ou 'warp' com 'trechos' [{de_s, warp:{type,bend,h,v,orientation,profile}}] e 'audio' comum (alterna o tipo por trecho)
    if 'warp' in E:
        wsp = E['warp']; warps = sorted([dict(t_['warp'], audio=wsp.get('audio'), de_s=float(t_['de_s'])) for t_ in wsp['trechos']], key=lambda d: d['de_s'])
    else:
        warps = [dict(E['arc'], de_s=0.0)]
    lay = spec['layout']
    centro = (lay['centro_x'] * 1.0, lay['centro_y'] * (H / W) * 1.0)           # y em unidades de largura (ortho horizontal = 2 -> x in [-1,1])
    gl = E.get('glitch'); cr_ = E.get('chromatic')
    folga_x = (float(gl['max_rel']) if gl else 0.0) + ((float(cr_['dist_rel']) + abs(float((cr_.get('audio') or {}).get('ganho', 0)))) if cr_ else 0.0)   # em fracao da largura (quadro x in [-1,1] = 2 larguras de meia)
    folga = {}; quadro = {}
    lim_y = H / W; cs = float(lay['canvas_larg_rel'])
    for k_, wd in enumerate(warps):
        # folga (bounding box): faixa percorrida pelo bend = base .. base+ganho (e simetrico no canvas); o texto deformado nao pode encostar na borda do canvas nem do quadro
        au = wd.get('audio') or {}
        g_ = float(au.get('ganho', 0)); b_lo = min(wd['bend'], wd['bend'] + g_); b_hi = max(wd['bend'], wd['bend'] + g_)
        for b in (-max(abs(b_lo), abs(b_hi)), max(abs(b_lo), abs(b_hi))):
            o = warp_ref_imagem(alfa, wd, b)
            folga['%d_%s_bend_%+.2f' % (k_, wd['type'], b)] = dict(area_relativa=round(float(o.sum() / max(alfa.sum(), 1e-9)), 4), alfa_na_borda=round(float(max(o[:2].max(), o[-2:].max(), o[:, :2].max(), o[:, -2:].max())), 3))
        for b in (b_lo, b_hi):
            o = warp_ref_imagem(alfa, wd, b)
            ys_, xs_ = np.nonzero(o > 0.05)
            x0f = centro[0] + (xs_.min() / N * 2 - 1) * cs - folga_x * 2; x1f = centro[0] + ((xs_.max() + 1) / N * 2 - 1) * cs + folga_x * 2
            y1f = centro[1] - (ys_.min() / N * 2 - 1) * cs; y0f = centro[1] - ((ys_.max() + 1) / N * 2 - 1) * cs      # y mundo (cima positivo)
            quadro['%d_%s_bend_%+.2f' % (k_, wd['type'], b)] = dict(x=[round(x0f, 3), round(x1f, 3)], y=[round(y0f, 3), round(y1f, 3)])
    folga_ok = all(f['alfa_na_borda'] < 0.01 for f in folga.values())    # area_relativa e informativa: fatores do perfil pro estica/comprimem o texto (Jacobiano), nao e recorte
    print('TEXTOFX folga', json.dumps(folga), 'ok=%s' % folga_ok, flush=True)
    folga_quadro_ok = all(q['x'][0] >= -0.97 and q['x'][1] <= 0.97 and q['y'][0] >= -lim_y * 0.97 and q['y'][1] <= lim_y * 0.97 for q in quadro.values())
    print('TEXTOFX folga_quadro', json.dumps(quadro), 'ok=%s' % folga_quadro_ok, flush=True)
    scB, bn0 = cena_texto('texto', (W, H), img, warps[0], spec['texto'], centro, cs, 2.0)
    plano = bpy.data.objects['texto_plano']; mats = [plano.data.materials[0]]; bendnodes = [bn0]
    for wd in warps[1:]:
        m_, bn_ = material_warp(img, wd, spec['texto'].get('cor', [1, 1, 1]), float(spec['texto'].get('intensidade', 1.0))); mats.append(m_); bendnodes.append(bn_)
    seg_de = lambda i: max(k_ for k_, wd in enumerate(warps) if wd['de_s'] <= i / fps + 1e-9)
    arc = warps[0]; bendnode = bendnodes[0]
    S_cache = {k: sinal(S, k) for k in ('kick', 'caixa', 'hat', 'baixo')}
    # regiao (px, origem embaixo) ocupada pelo canvas, para as faixas do glitch
    ch_px = lay['canvas_larg_rel'] * W; cy_px = H / 2 + lay['centro_y'] * H / 2
    canvas_px = (int(cy_px - ch_px / 2), int(ch_px))
    cfg_full = dict(texto=True, glitch=E.get('glitch'), chromatic=E.get('chromatic'))

    def monta(cfg):
        scA.render.use_compositing = True
        return Comp(scA, scB, W, H, canvas_px, cfg)

    def render_quadro(q, caminho):
        scA.frame_set(q); scB.frame_current = q
        scA.render.image_settings.file_format = 'PNG'; scA.render.image_settings.color_mode = 'RGB'; scA.render.filepath = caminho
        bpy.ops.render.render(write_still=True)

    if modo == 'fidelidade':
        fidelidade(spec, arc, img, alfa, out_dir); return
    if modo == 'bench':
        bench(spec, E, S_cache, W, canvas_px, scA, scB, bendnode, nf, out_dir, monta, render_quadro); return
    # ---- render completo
    comp = monta(cfg_full)
    fdir = out_dir + '/frames'; shutil.rmtree(fdir, ignore_errors=True); os.makedirs(fdir)
    t = time.perf_counter(); por_quadro = []; vals = []
    for i in range(nf):
        sg = seg_de(i); plano.data.materials[0] = mats[sg]
        v = valores_quadro(i, dict(E, arc=warps[sg]), S_cache, W, 0); v['trecho'] = sg; v['tipo'] = warps[sg]['type']; vals.append(v); aplica(v, bendnodes[sg], comp)
        tq = time.perf_counter(); render_quadro(i + 1, barra('%s/f_%05d.png' % (fdir, i + 1))); por_quadro.append(time.perf_counter() - tq)
        print('TEXTOFX q %d/%d %.2fs' % (i + 1, nf, por_quadro[-1]), flush=True)
    tm['render'] = time.perf_counter() - t; tm['per_frame_avg'] = tm['render'] / nf
    # ---- "antes": mesmos quadros sem texto (compositor so com o fundo)
    k = np.asarray(S_cache['kick']); c = np.asarray(S_cache['caixa'])
    segs = np.array([v['trecho'] for v in vals])
    if len(warps) > 1:      # um quadro de pico de kick por trecho + pico da caixa + fim
        idx = sorted(set([int(np.where(segs == q_)[0][np.argmax(k[segs == q_])]) + 1 for q_ in range(len(warps)) if (segs == q_).any()] + [int(np.argmax(c)) + 1, nf]))
    else:
        idx = sorted(set([int(np.argmin(k + c)) + 1, int(np.argmax(k)) + 1, int(np.argmax(c)) + 1, nf // 2, int(nf * 0.8), nf]))
    comp0 = monta(dict(texto=False))
    antes = []
    for q in idx:
        p = barra('%s/antes_%05d.png' % (out_dir, q)); render_quadro(q, p); antes.append(p)
    depois = [barra('%s/f_%05d.png' % (fdir, q)) for q in idx]
    folha_antes_depois(antes, depois, idx, out_dir + '/folha_antes_depois.png', vals)
    # ---- encode + faststart + inspecao
    t = time.perf_counter()
    mp4 = barra(out_dir + '/' + spec['saida']['nome_mp4'])
    RJ.encode(fdir, nf, fps, W, H, audio, t0, mp4, True, False)
    import mp4_util
    mp4_util.faststart(mp4); info = mp4_util.inspeciona(mp4)
    tm['encode'] = time.perf_counter() - t
    for q in idx:
        pass
    shutil.rmtree(fdir, ignore_errors=True)
    res = dict(schema='visualizer.texto_fx.result.v0', mp4=mp4, nf=nf, fps=fps, t0=t0, dur=dur, resolucao=[W, H], motor=sp['motor'], amostras=sp['amostras'],
               timings_s={k: round(v, 3) for k, v in tm.items()}, por_quadro_s=[round(x, 3) for x in por_quadro], quadros_antes_depois=idx,
               texto=info_bmp, folga=dict(ok=folga_ok and folga_quadro_ok, canvas=folga, quadro=quadro), efeitos=spec['efeitos'], mp4_info=dict(faststart=info.get('faststart'), bytes=info.get('bytes')),
               glitch_quadros_ativos=sum(1 for v in vals if v.get('glitch_on')), trechos=[dict(de_s=wd['de_s'], warp={k_: wd[k_] for k_ in wd if k_ not in ('audio', 'de_s')}) for wd in warps])
    json.dump(res, open(out_dir + '/texto_fx_result.json', 'w'), indent=1)
    print('TEXTOFX_OK', json.dumps(dict(mp4=mp4, per_frame_avg=round(tm['per_frame_avg'], 3), render=round(tm['render'], 1))), flush=True)


def folha_antes_depois(antes, depois, idx, saida, vals):
    def lin(ps):
        return np.concatenate([RJ._carrega(p)[:, :, :3] for p in ps], axis=1)
    a, d = lin(antes), lin(depois)
    g = np.concatenate([d, a], axis=0)            # origem inferior: 'depois' em cima? (array bottom-origin: ultima linha do array = topo) -> a (antes) no topo
    g = np.concatenate([g, np.ones(g.shape[:2] + (1,), np.float32)], axis=2)
    RJ._grava(g[::2, ::2], saida)


def bench(spec, E, S_cache, W, canvas_px, scA, scB, bendnode, nf, out_dir, monta, render_quadro):
    """Tempo por efeito: mesmos quadros (os de maior kick/caixa) em 4 configuracoes; 1 quadro de aquecimento por configuracao."""
    k = S_cache['kick']; c = S_cache['caixa']
    ordem = list(np.argsort(-(k + c))[:8])
    cfgs = [('so_cena', dict(texto=False)), ('+arc', dict(texto=True)), ('+arc+chromatic', dict(texto=True, chromatic=E.get('chromatic'))),
            ('+arc+chromatic+glitch', dict(texto=True, chromatic=E.get('chromatic'), glitch=E.get('glitch')))]
    res = {}
    for nome, cfg in cfgs:
        comp = monta(cfg)
        render_quadro(1, barra(out_dir + '/bench_warm.png'))
        tt = []
        for i in ordem:
            v = valores_quadro(int(i), E, S_cache, W, 0); aplica(v, bendnode, comp)
            t = time.perf_counter(); render_quadro(int(i) + 1, barra(out_dir + '/bench.png')); tt.append(time.perf_counter() - t)
        res[nome] = round(float(np.median(tt)), 4)
        print('TEXTOFX bench', nome, res[nome], flush=True)
    json.dump(res, open(out_dir + '/bench.json', 'w'), indent=1)


def _render_fid(sc, n, caminho, exr=False):
    sc.render.image_settings.file_format = 'OPEN_EXR' if exr else 'PNG'
    sc.render.image_settings.color_mode = 'RGB' if exr else 'RGBA'
    if exr:
        sc.render.image_settings.color_depth = '32'
    sc.render.filepath = barra(caminho)
    bpy.ops.render.render(write_still=True, scene=sc.name)
    im = bpy.data.images.load(caminho, check_existing=False)
    a = np.array(im.pixels[:], np.float32).reshape(n, n, 4)[::-1].copy(); bpy.data.images.remove(im)     # origem no topo
    return a


def fidelidade(spec, arc, img, alfa, out_dir):
    """Fidelidade contra o FX Lab (fixture gerada por gerar_fixture_warp.mjs a partir de warp.mjs): (1) warp_ponto vs fixture (grade 13x13 e centros 32x32);
    (2) shader (sonda EXR 32 bits, 32x32) vs fixture; (3) alfa do texto: shader vs replica Node do warpPass vs referencia numpy (MAE, IoU, centro de massa);
    (4) sentido do bend>0. Escreve fidelidade_fxlab.json."""
    import subprocess
    fx = json.load(open(os.path.join(AQUI, 'exemplos_spec', 'warp_fixture_fxlab.json')))
    res = dict(schema='visualizer.texto_fx.fidelidade_fxlab.v0', fixture_warp_sha1=fx['warp_sha1'], casos=[])
    N = alfa.shape[0]; n = 512
    # alfa em float32 para o Node (mesmo bitmap que o shader usa)
    f32 = out_dir + '/alfa_bitmap.f32'; np.ascontiguousarray(alfa, np.float32).tofile(f32)
    node = shutil.which('node')
    if node:
        subprocess.run([node, os.path.join(AQUI, 'gerar_fixture_warp.mjs'), '--imagem', f32, str(N), out_dir + '/fxlab_img'], check=True, capture_output=True)
    yy, xx = np.mgrid[0:n, 0:n]
    cm = lambda m: (float((m * xx).sum() / max(m.sum(), 1e-9)), float((m * yy).sum() / max(m.sum(), 1e-9)))
    iou_ = lambda a, b: float(((a > 0.5) & (b > 0.5)).sum() / max(1, ((a > 0.5) | (b > 0.5)).sum()))
    for c in fx['casos']:
        e = dict(arc, **c['warp']); b = float(e['bend'])
        # (1) funcao pura vs fixture
        g = np.array(c['grade']); sx, sy = warp_ponto(g[:, 0], g[:, 1], e, b)
        err_grade = float(max(np.abs(sx - g[:, 2]).max(), np.abs(sy - g[:, 3]).max()))
        k = c['centros']['n']; ii = (np.arange(k) + 0.5) / k * 2 - 1; px, py = np.meshgrid(ii, ii)
        sx2, sy2 = warp_ponto(px.ravel(), py.ravel(), e, b)
        err_cent = float(max(np.abs(sx2 - np.array(c['centros']['sx'])).max(), np.abs(sy2 - np.array(c['centros']['sy'])).max()))
        # (2) shader (sonda) vs fixture
        sc, _bn = cena_texto('sonda', (k, k), None, e, spec['texto'], (0, 0), 1.0, 2.0, sonda=True)
        sc.render.engine = 'BLENDER_EEVEE'; sc.render.filter_size = 0.0; sc.render.dither_intensity = 0.0
        try:
            sc.eevee.taa_render_samples = 1
        except Exception:
            pass
        sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = False
        a = _render_fid(sc, k, out_dir + '/sonda.exr', exr=True)
        shx = (a[..., 0] - 0.5) * 4; shy = (a[..., 1] - 0.5) * 4
        err_shader = float(max(np.abs(shx.ravel() - np.array(c['centros']['sx'])).max(), np.abs(shy.ravel() - np.array(c['centros']['sy'])).max()))
        bpy.data.scenes.remove(sc)
        # (3) alfa do texto
        sc, _bn = cena_texto('fid', (n, n), img, e, spec['texto'], (0, 0), 1.0, 2.0)
        al = _render_fid(sc, n, out_dir + '/fid.png')[..., 3]
        bpy.data.scenes.remove(sc)
        ref = warp_ref_imagem(alfa, e, b, n_out=n)
        r = dict(caso=c['nome'], erro_max_ponto_grade=err_grade, erro_max_ponto_centros=err_cent, erro_max_ponto_shader=err_shader,
                 shader_vs_numpy=dict(mae_alfa=round(float(np.abs(al - ref).mean()), 5), iou=round(iou_(al, ref), 4)))
        if node:
            fl = np.fromfile(out_dir + '/fxlab_img/' + c['nome'] + '.f32', np.float32).reshape(N, N)
            fl = fl.reshape(n, N // n, n, N // n).mean(axis=(1, 3))
            r['shader_vs_fxlab'] = dict(mae_alfa=round(float(np.abs(al - fl).mean()), 5), iou=round(iou_(al, fl), 4),
                                         dcm_px=[round(cm(al)[0] - cm(fl)[0], 3), round(cm(al)[1] - cm(fl)[1], 3)])
            r['numpy_vs_fxlab'] = dict(mae_alfa=round(float(np.abs(ref - fl).mean()), 5), iou=round(iou_(ref, fl), 4))
        res['casos'].append(r)
        print('TEXTOFX fid', json.dumps(r), flush=True)
    # (4) sentido: bend>0 -> centro sobe? linha do topo do texto na coluna central vs colunas laterais (topo-origem: menor indice = mais alto)
    ref = warp_ref_imagem(alfa, dict(arc, bend=0.4, h=0, v=0, orientation='horizontal'), 0.4, n_out=n)
    topo = lambda cols: int(np.nonzero(ref[:, cols].max(1) > 0.5)[0].min())
    res['sentido_bend_positivo'] = 'centro SOBE (arco convexo, tipo arch)' if topo(slice(n // 2 - 8, n // 2 + 8)) < topo(slice(int(n * 0.17), int(n * 0.23))) else 'centro DESCE'
    ious = [c['shader_vs_fxlab']['iou'] for c in res['casos'] if 'shader_vs_fxlab' in c]
    res['pior_iou_shader_vs_fxlab'] = min(ious) if ious else None
    res['pior_dcm_px'] = max(max(abs(d) for d in c['shader_vs_fxlab']['dcm_px']) for c in res['casos'] if 'shader_vs_fxlab' in c) if ious else None
    res['tolerancias'] = dict(erro_ponto=3e-3, iou=0.99)
    res['max_erro_ponto'] = max(max(c['erro_max_ponto_grade'], c['erro_max_ponto_centros'], c['erro_max_ponto_shader']) for c in res['casos'])
    res['ok'] = bool(res['max_erro_ponto'] <= 3e-3 and (res['pior_iou_shader_vs_fxlab'] or 1) >= 0.99)
    json.dump(res, open(out_dir + '/fidelidade_fxlab.json', 'w'), indent=1)
    print('TEXTOFX_FID_OK', json.dumps(dict(ok=res['ok'], max_erro_ponto=res['max_erro_ponto'], pior_iou=res['pior_iou_shader_vs_fxlab'], pior_dcm_px=res['pior_dcm_px'], sentido=res['sentido_bend_positivo'])), flush=True)


if __name__ == '__main__':
    main()
