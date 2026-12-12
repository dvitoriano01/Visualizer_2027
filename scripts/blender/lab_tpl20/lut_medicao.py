# MEDICAO do caminho "LUT 3D / paleta no Blender 5.2" sobre o ico_tunel (mesmo trecho do texto FX: auto_drop 5 s, t0=42,733 s).
# Caminhos medidos (cada um com o LUT teal-orange 33^3 e/ou o de 3 cores):
#   disp  = OCIO: view "<view> + <LUT>" (display colorspace com o .cube DEPOIS do view transform)           -> config OCIO propria (env OCIO)
#   look  = OCIO: Look "LUT <nome>" (aplicado ANTES do view transform, em sRGB codificado)                  -> config OCIO propria
#   conv  = compositor: no Convert Colorspace (Linear Rec.709 -> "Grade <nome>" = sRGB cod. + .cube + linear) -> config OCIO propria
#   ramp  = compositor: luminancia codificada -> Color Ramp de 32 paradas (so paleta de 3 cores)              -> sem OCIO
#   np    = pos-processo numpy (interpolacao trilinear do .cube) sobre o PNG ja renderizado (display-referido)
# Modos (apos "--"):  motor=EEVEE|CYCLES [semocio=1]   -> renderiza as variantes e grava PNG + tempos em lab/lut_medicao/
#                     analise=1                          -> compara tudo (numpy) e gera json/folha em renders/iterations/
# Rodar com a env OCIO=F:/Projetos_2/Visualizer_2027/lab/ocio_lut/config.ocio (gerada por lut_gerar.py), exceto semocio=1.
import bpy, sys, os, json, time, math, importlib.util, shutil
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import job_params as J
RAIZ = 'F:/Projetos_2/Visualizer_2027'
OUT = RAIZ + '/lab/lut_medicao'
ITER = RAIZ + '/renders/iterations'
sys.path.insert(0, AQUI)
import lut_gerar as G


def _rj():
    s = importlib.util.spec_from_file_location('rodar_job', os.path.join(AQUI, 'rodar_job.py'))
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


# ------------------------------------------------------------------ numpy: aplica .cube (trilinear). img float 0-1 (H,W,3) codificada
def aplica_cube(img, lut):
    n = lut.shape[0]
    x = np.clip(img, 0, 1) * (n - 1)
    i0 = np.minimum(np.floor(x).astype(np.int32), n - 2); f = (x - i0).astype(np.float32)
    r0, g0, b0 = i0[..., 0], i0[..., 1], i0[..., 2]; fr, fg, fb = f[..., 0:1], f[..., 1:2], f[..., 2:3]
    def L(dr, dg, db):
        return lut[b0 + db, g0 + dg, r0 + dr]
    c00 = L(0, 0, 0) * (1 - fr) + L(1, 0, 0) * fr; c10 = L(0, 1, 0) * (1 - fr) + L(1, 1, 0) * fr
    c01 = L(0, 0, 1) * (1 - fr) + L(1, 0, 1) * fr; c11 = L(0, 1, 1) * (1 - fr) + L(1, 1, 1) * fr
    c0 = c00 * (1 - fg) + c10 * fg; c1 = c01 * (1 - fg) + c11 * fg
    return c0 * (1 - fb) + c1 * fb


def srgb_para_linear(c):
    c = np.asarray(c, np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def u8(png):
    """PNG 8 bits -> inteiros (H,W,3) (valores codificados crus)."""
    im = bpy.data.images.load(png, check_existing=False); im.colorspace_settings.name = 'Non-Color'
    w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    return np.rint(a.reshape(h, w, 4)[..., :3] * 255).astype(np.int16)


def grava_u8(arr, png):
    h, w = arr.shape[:2]
    im = bpy.data.images.new('tmp', w, h, alpha=False); im.colorspace_settings.name = 'Non-Color'
    a = np.ones((h, w, 4), np.float32); a[..., :3] = arr / 255.0
    im.pixels.foreach_set(a.ravel()); im.file_format = 'PNG'; im.filepath_raw = png; im.save(); bpy.data.images.remove(im)


# ------------------------------------------------------------------ variantes
NOMES_LUT = {'teal': 'TealOrange', '3c': 'TresCores'}


def copia_comp(sc, nome):
    """Copia o grupo de compositor do T1 (T1_Pos, ja existe) e devolve (grupo, no de saida, socket que alimenta a saida): o grade entra ANTES da saida."""
    ng = sc.compositing_node_group.copy(); ng.name = nome
    out = [n for n in ng.nodes if n.bl_idname == 'NodeGroupOutput'][0]
    lk = [l for l in ng.links if l.to_node == out and l.to_socket.identifier == out.inputs[0].identifier][0]
    return ng, out, lk


def monta_comp_conv(sc, nome_lut):
    ng, out, lk = copia_comp(sc, 'conv_' + nome_lut)
    src = lk.from_socket; ng.links.remove(lk)
    cv = ng.nodes.new('CompositorNodeConvertColorSpace'); cv.from_color_space = 'Linear Rec.709'; cv.to_color_space = 'Grade ' + nome_lut
    ng.links.new(src, cv.inputs['Image']); ng.links.new(cv.outputs['Image'], out.inputs[0])
    return ng


def monta_comp_ramp(sc):
    """Mapa de gradiente de 3 cores por luminancia: luma linear -> sRGB codificado -> Color Ramp (32 paradas, cores em linear) -> saida."""
    ng, out, lk = copia_comp(sc, 'ramp_3c')
    src = lk.from_socket; ng.links.remove(lk)
    N, L = ng.nodes, ng.links
    en = N.new('CompositorNodeConvertColorSpace'); en.from_color_space = 'Linear Rec.709'; en.to_color_space = 'sRGB Encoded Rec.709'
    L.new(src, en.inputs['Image'])                                       # luminancia calculada no espaco CODIFICADO (igual ao LUT .cube)
    bw = N.new('CompositorNodeRGBToBW'); L.new(en.outputs['Image'], bw.inputs['Image'])
    sp = N.new('CompositorNodeSeparateColor'); L.new(bw.outputs['Val'], sp.inputs['Image'])
    ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.interpolation = 'LINEAR'
    n = 32
    while len(cr.elements) < n:
        cr.elements.new(0.5)
    for i, el in enumerate(cr.elements):
        p = i / (n - 1); el.position = p
        rgb = G.tres_cores(np.array([[p, p, p]]))[0]                      # gradiente codificado -> cor da parada em LINEAR (o compositor trabalha em linear)
        lin = srgb_para_linear(rgb); el.color = (float(lin[0]), float(lin[1]), float(lin[2]), 1.0)
    L.new(sp.outputs['Red'], ramp.inputs['Fac'])
    L.new(ramp.outputs['Color'], out.inputs[0])
    return ng


def variantes(v0):
    """(nome -> dict(view, look, comp)). v0 = view do projeto (Khronos PBR Neutral)."""
    V = {}
    for pre, vw in (('s', 'Standard'), ('k', v0)):
        V[pre + '_base'] = dict(view=vw, look='None', comp=None)
        V[pre + '_disp_teal'] = dict(view=vw + ' + TealOrange', look='None', comp=None)
        V[pre + '_look_teal'] = dict(view=vw, look='LUT TealOrange', comp=None)
        V[pre + '_conv_teal'] = dict(view=vw, look='None', comp=('conv', 'TealOrange'))
        V[pre + '_disp_3c'] = dict(view=vw + ' + TresCores', look='None', comp=None)
        V[pre + '_ramp_3c'] = dict(view=vw, look='None', comp=('ramp', None))
    V['s_look_3c'] = dict(view='Standard', look='LUT TresCores', comp=None)
    V['s_conv_3c'] = dict(view='Standard', look='None', comp=('conv', 'TresCores'))
    return V


def render_motor(motor, semocio):
    RJ = _rj()
    base = json.load(open(AQUI + '/exemplos_spec/vitrine_ico_sweet_9x16.spec.json', encoding='utf-8'))
    base.update(job_id='lut_medicao', motor=motor, amostras=8 if motor == 'EEVEE' else 16, resolucao_pct=50)
    base['janela'] = dict(auto_drop=True, dur_s=5)
    os.makedirs(OUT, exist_ok=True)
    base['saida'] = dict(pasta=OUT, mux_audio=False)
    sp = RJ.validar(base); fps = sp['fps']; audio = sp['midia']['audio']
    caminho, _a, _r = RJ.resolver_analise(sp, OUT)
    t0, dur, _tot = RJ.escolher_janela(sp, caminho, fps)
    nf = int(round(dur * fps))
    import job_t1
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S, _ctx, _rel = job_t1.montar(sp, os.path.dirname(caminho), os.path.basename(caminho)[:-len(J.ANALISE_SUFIXO)], audio, t0, nf, fps)
    sc = bpy.context.scene
    v0 = sc.view_settings.view_transform; look0 = sc.view_settings.look; ev0 = sc.view_settings.exposure
    print('LUTMED projeto: view=%s look=%s exposure=%s engine=%s compositing_group=%s' % (v0, look0, ev0, sc.render.engine, sc.compositing_node_group), flush=True)
    V = variantes(v0)
    if semocio:
        V = {k: V[k] for k in ('s_base', 'k_base')}
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.color_depth = '8'
    sc.render.dither_intensity = 0.0                                # medicao: sem ruido de dither (o padrao de producao e 1.0)
    comp0 = sc.compositing_node_group; usa0 = sc.render.use_compositing
    comps = {}
    if not semocio:
        for nome, d in V.items():
            if d['comp']:
                chave = d['comp']
                if chave not in comps:
                    comps[chave] = monta_comp_conv(sc, chave[1]) if chave[0] == 'conv' else monta_comp_ramp(sc)
    k = np.asarray(S.clip(S.kick), np.float32); q_eval = int(np.argmax(k)) + 1
    tempos_q = [10, 35, 60, 85, 110, 135]
    pref = ('semocio_' if semocio else '') + motor + '_'

    def configura(d):
        sc.view_settings.view_transform = d['view']; sc.view_settings.look = d['look']; sc.view_settings.exposure = ev0
        if d['comp']:
            sc.compositing_node_group = comps[d['comp']]; sc.render.use_compositing = True
        else:
            sc.compositing_node_group = comp0; sc.render.use_compositing = usa0

    def render(q, png):
        sc.frame_set(q); sc.render.filepath = png
        t = time.perf_counter(); bpy.ops.render.render(write_still=True); return time.perf_counter() - t

    res = dict(motor=motor, q_eval=q_eval, view_projeto=v0, look_projeto=look0, nf=nf, t0=t0, fps=fps, variantes=list(V), tempos_s={n: [] for n in V})
    # qualidade: determinismo (mesma variante base, 2x) e quadro de avaliacao de todas as variantes
    configura(V['s_base']); render(q_eval, OUT + '/' + pref + 'aquec.png')       # aquecimento (shaders, cache)
    for nome, d in V.items():
        configura(d); render(q_eval, '%s/%s%s.png' % (OUT, pref, nome))
    if not semocio:
        configura(V['k_base']); render(q_eval, OUT + '/' + pref + 'k_base_repete.png')
        # tempos: quadros externos, todas as variantes intercaladas por quadro
        for q in tempos_q:
            for nome, d in V.items():
                configura(d); res['tempos_s'][nome].append(render(q, OUT + '/tmp_t.png'))
        res['mediana_s'] = {n: round(float(np.median(t)), 4) for n, t in res['tempos_s'].items()}
        res['extra_s_vs_base'] = {n: round(res['mediana_s'][n] - res['mediana_s'][('s_' if n.startswith('s_') else 'k_') + 'base'], 4) for n in V}
        res['tempos_s'] = {n: [round(x, 3) for x in t] for n, t in res['tempos_s'].items()}
        res['bandas'] = teste_bandas(sc)
    json.dump(res, open('%s/%sresultado.json' % (OUT, pref), 'w'), indent=1)
    print('LUTMED_OK', motor, json.dumps(res.get('mediana_s', {})), flush=True)


def bandas_stats(a):
    """a: (1024,3) inteiros 8 bits ao longo da rampa. niveis unicos, maior degrau (salto entre vizinhos) e maior plato (px seguidos com o mesmo valor)."""
    def plato(v):
        m = c_ = 1
        for i in range(1, len(v)):
            c_ = c_ + 1 if v[i] == v[i - 1] else 1; m = max(m, c_)
        return m
    return dict(niveis_unicos=[int(len(np.unique(a[:, c]))) for c in range(3)], maior_degrau=[int(np.abs(np.diff(a[:, c])).max()) for c in range(3)], maior_plato_px=[plato(a[:, c]) for c in range(3)])


def teste_bandas(sc):
    """Rampa neutra 1024 px (linear float, valores = sRGB codificado uniforme) salva com save_render nas views/looks; conta niveis unicos e o maior degrau."""
    W, H = 1024, 8
    x = np.linspace(0, 1, W); lin = srgb_para_linear(x).astype(np.float32)
    px = np.ones((H, W, 4), np.float32); px[..., 0] = px[..., 1] = px[..., 2] = lin[None, :]
    im = bpy.data.images.new('rampa', W, H, float_buffer=True); im.colorspace_settings.name = 'Linear Rec.709'
    im.pixels.foreach_set(px.ravel())
    s2 = bpy.data.scenes.new('bandas'); s2.display_settings.display_device = 'sRGB'
    s2.render.image_settings.file_format = 'PNG'; s2.render.image_settings.color_mode = 'RGB'; s2.render.image_settings.color_depth = '8'
    s2.view_settings.view_transform = 'Standard'
    out = {}
    casos = {'sem_lut(Standard)': ('Standard', 'None'), 'disp_teal': ('Standard + TealOrange', 'None'), 'look_teal': ('Standard', 'LUT TealOrange'), 'disp_3c': ('Standard + TresCores', 'None')}
    lut_t, _ = G.grade_cube(G.teal_orange); lut_3, _ = G.grade_cube(G.tres_cores)
    for dither in (0.0, 1.0):
        s2.render.dither_intensity = dither
        for nome, (vw, lk) in casos.items():
            s2.view_settings.view_transform = vw; s2.view_settings.look = lk
            p = '%s/rampa_%s_d%d.png' % (OUT, nome.split('(')[0], int(dither)); im.save_render(p, scene=s2)
            a = u8(p)[0]
            out['%s_dither%d' % (nome, int(dither))] = bandas_stats(a)
    # referencia numpy (trilinear) para os mesmos LUTs, 8 bits sem dither
    rampa = np.repeat(x[None, :, None], 3, 2).astype(np.float32)         # rampa em FLOAT (como a do Blender), saida arredondada a 8 bits
    for nome, lut in (('np_teal', lut_t), ('np_3c', lut_3)):
        a = np.rint(aplica_cube(rampa, lut)[0] * 255).astype(int)
        out[nome] = bandas_stats(a)
    bpy.data.scenes.remove(s2); bpy.data.images.remove(im)
    return out


# ------------------------------------------------------------------ analise (numpy puro sobre os PNGs)
def analise():
    lut_t = G.le_cube(G.LUT_DIR + '/teal_orange_33.cube'); lut_3 = G.le_cube(G.LUT_DIR + '/tres_cores_33.cube')
    R = {}
    for motor in ('EEVEE', 'CYCLES'):
        pj = '%s/%s_resultado.json' % (OUT, motor)
        if not os.path.exists(pj):
            continue
        meta = json.load(open(pj)); r = dict(meta=dict(q_eval=meta['q_eval'], view_projeto=meta['view_projeto']), extra_s=meta['extra_s_vs_base'], mediana_s=meta['mediana_s'], bandas=meta['bandas'], variantes={})
        img = {n: u8('%s/%s_%s.png' % (OUT, motor, n)) for n in meta['variantes']}
        rep = u8('%s/%s_k_base_repete.png' % (OUT, motor))
        r['determinismo_k_base'] = dict(max_dif=int(np.abs(rep - img['k_base']).max()), n_dif=int((rep != img['k_base']).any(-1).sum()))
        for pre in ('s', 'k'):
            base = img[pre + '_base']
            refs = {'teal': np.rint(aplica_cube(base / 255.0, lut_t) * 255).astype(np.int16), '3c': np.rint(aplica_cube(base / 255.0, lut_3) * 255).astype(np.int16)}
            for n in meta['variantes']:
                if not n.startswith(pre + '_') or n.endswith('_base'):
                    continue
                lut = 'teal' if 'teal' in n else '3c'
                d = np.abs(img[n] - refs[lut]).astype(np.float32)
                dbase = np.abs(img[n] - base).astype(np.float32)
                cl = lambda a: dict(alto255=round(float((a == 255).any(-1).mean()), 4), baixo0=round(float((a == 0).any(-1).mean()), 4))
                r['variantes'][n] = dict(dif_vs_numpy_pos_view=dict(mae=round(float(d.mean()), 3), p99=float(np.percentile(d, 99)), max=int(d.max()), frac_gt2=round(float((d.max(-1) > 2).mean()), 4)),
                                         efeito_vs_base_mae=round(float(dbase.mean()), 2), pix_clip=cl(img[n]), pix_clip_base=cl(base))
        R[motor] = r
    # EEVEE x Cycles: o MESMO efeito (variante - base) deve ser igual -> compara a transformacao: aplicada no pixel-base de cada motor, a diferenca entre variantes de motor
    if 'EEVEE' in R and 'CYCLES' in R:
        # comparacao mais util: cada motor vs seu proprio numpy (ja em R[motor][variantes]); aqui so a diferenca de erro entre motores
        R['eevee_vs_cycles_erro_numpy'] = {n: [R['EEVEE']['variantes'][n]['dif_vs_numpy_pos_view']['mae'], R['CYCLES']['variantes'][n]['dif_vs_numpy_pos_view']['mae']] for n in R['EEVEE']['variantes']}
    # config OCIO propria vs padrao: a view do projeto sem LUT sai identica?
    if os.path.exists(OUT + '/semocio_EEVEE_k_base.png') and os.path.exists(OUT + '/EEVEE_k_base.png'):
        a = u8(OUT + '/semocio_EEVEE_k_base.png'); b = u8(OUT + '/EEVEE_k_base.png'); c = u8(OUT + '/semocio_EEVEE_s_base.png'); d = u8(OUT + '/EEVEE_s_base.png')
        R['config_propria_vs_padrao'] = dict(k_base_max_dif=int(np.abs(a - b).max()), s_base_max_dif=int(np.abs(c - d).max()))
    # tempo do numpy (pos-processo) em 540x960 e 1080x1920
    if 'EEVEE' in R:
        base = u8(OUT + '/EEVEE_k_base.png') / 255.0; ts = {}
        for nome, im_ in (('540x960', base), ('1080x1920', np.repeat(np.repeat(base, 2, 0), 2, 1))):
            tt = []
            for _ in range(5):
                t = time.perf_counter(); aplica_cube(im_.astype(np.float32), lut_t); tt.append(time.perf_counter() - t)
            ts[nome] = round(float(np.median(tt)), 3)
        R['numpy_trilinear_s_por_quadro'] = ts
    R['lut'] = json.load(open(G.LUT_DIR + '/lut_info.json'))
    json.dump(R, open(ITER + '/lut_medicao_resultado.json', 'w'), indent=1)
    folha(R)
    print('LUTMED_ANALISE_OK', json.dumps(R.get('numpy_trilinear_s_por_quadro')), flush=True)


def folha(R):
    linhas = []
    for motor in ('EEVEE', 'CYCLES'):
        if motor not in R:
            continue
        for pre, nomes in (('k', ['k_base', 'k_disp_teal', 'k_look_teal', 'k_conv_teal', 'k_disp_3c', 'k_ramp_3c']), ('s', ['s_base', 's_disp_teal', 's_look_teal', 's_conv_teal', 's_disp_3c', 's_ramp_3c'])):
            if motor == 'CYCLES' and pre == 's':
                continue
            linhas.append(np.concatenate([u8('%s/%s_%s.png' % (OUT, motor, n))[::-1][::2, ::2] for n in nomes], axis=1))   # PNG carregado vem de baixo p/ cima: inverte e reduz 2x
    grava_u8(np.concatenate(linhas, axis=0)[::-1].astype(np.float32), ITER + '/lut_medicao_folha.png')


if __name__ == '__main__':
    a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:] if '=' in x)
    if a.get('analise'):
        analise()
    else:
        render_motor(a['motor'].upper(), bool(a.get('semocio')))
