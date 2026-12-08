# C5 / cenario — a FOTO como cenario 3D (frente + fundo reconstruido) com profundidade por IA e seguidor de camera.
# REUSO (sem copia): lab_c1_cenario_img/07_foto3d_gn.py (add_foto3d), 09_profundidade_ia.py (ia_disparity, afina, calibra_perto,
# fundo, fundo_cor), 08_profundidade_pistas.py (depth_cues -> relevo fino), 01_fonte_teste.py (save_gray).
# Logica de encadeamento COPIADA de lab_c1_cenario_img/c3_dentro.py (linhas 73-111, iter17), sem depender do .blend do T1.
import bpy, os, sys, math, importlib.util, numpy as np
from mathutils import Matrix, Vector


def _mod(pasta, fn):
    if pasta not in sys.path: sys.path.insert(0, pasta)
    sp = importlib.util.spec_from_file_location('c5_' + fn[:2], os.path.join(pasta, fn)); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def foto3d(sc, P, C0, cam, alvo_pt, tag):
    """C0 = matriz da camera no quadro 1; alvo_pt = centro do cubo. Devolve (objetos, info)."""
    F01, G, F08, F09 = (_mod(P.C1, f) for f in ('01_fonte_teste.py', '07_foto3d_gn.py', '08_profundidade_pistas.py', '09_profundidade_ia.py'))
    X = P.CENA; foto = P.FOTO
    dn = (alvo_pt - C0.translation).length
    rgb = F08.F05.load_small(foto, F08.X['work_w']).astype(np.float32); hh, wd = rgb.shape[:2]; asp_f = hh / wd
    # lente da camera da foto: a foto (sensor horizontal) cobre o quadro 9:16 do render (sensor AUTO = vertical no retrato) com sobra
    rw, rh = P.RENDER['res']; s2 = cam.data.sensor_width / 2; L = cam.data.lens
    th_v = s2 / L if rh >= rw else s2 * rh / rw / L; th_h = th_v * rw / rh
    lens_src = X['over'] * min(s2 / th_h, s2 * asp_f / th_v)
    d = F09.ia_disparity(rgb); d, _ = F09.afina(d); _, rel, _ = F08.depth_cues(foto)
    if X.get('planos'):
        import c5_planos
        d, frac = c5_planos.planifica(d); print('C5 planos: %.0f%% da foto em planos' % (100 * frac), flush=True)
    far = dn * X['alvo'] * X['longe_rel']; M = C0.copy(); giro = (0.0, 0.0)
    if X['centro']:   # o ponto mais FUNDO da foto (fim do beco/estrada) cai no eixo do cubo (c3_dentro iter11/15)
        from scipy import ndimage as ndi
        ds = ndi.gaussian_filter(d, 6.0).copy(); z0, z1, x0, x1 = X['centro_zona']; zona = np.zeros_like(ds, bool)
        zona[int(hh * (1 - z1)):int(hh * (1 - z0)), int(wd * x0):int(wd * x1)] = True; ds[~zona] = np.inf
        ys, xs = np.nonzero(ds <= np.percentile(ds[zona], 100 * X['fundo_frac']))
        u, v = (xs.mean() + 0.5) / wd, (ys.mean() + 0.5) / hh; lim = math.radians(X['centro_max']); sw = cam.data.sensor_width
        th = max(-lim, min(lim, math.atan((u - 0.5) * sw / lens_src))); al = max(-lim, min(lim, X['centro_v'] * math.atan((v - 0.5) * sw * asp_f / lens_src)))
        M = M @ Matrix.Rotation(-al, 4, 'X') @ Matrix.Rotation(th, 4, 'Y'); giro = (math.degrees(th), math.degrees(al))
    if rw > rh:   # 16:9: a foto sobe no quadro para o chao aparecer sob o cubo
        M = M @ Matrix.Rotation(math.atan(X['sobe_h'] * 2 * th_v), 4, 'X')
    if X.get('caixa'):
        from scipy import ndimage as ndi
        import c5_planos
        ds = ndi.gaussian_filter(d, 6.0).copy(); z0, z1, x0, x1 = X['centro_zona']; zona = np.zeros_like(ds, bool)
        zona[int(hh * (1 - z1)):int(hh * (1 - z0)), int(wd * x0):int(wd * x1)] = True; ds[~zona] = np.inf
        ys, xs = np.nonzero(ds <= np.percentile(ds[zona], 100 * X['fundo_frac']))
        ia = d
        d, usados = c5_planos.caixa(d, (xs.mean() + 0.5) / wd, (ys.mean() + 0.5) / hh, planos=X.get('planos_caixa'))
        import c5_receita; c5_receita.freia(P, ia, d)
        rel = np.full_like(rel, 0.5); print('C5 caixa:', usados, flush=True)
    near = F09.calibra_perto(d, dn * X['alvo'], dn * X['perto_min_rel'], far)
    os.makedirs(P.LAB, exist_ok=True); pre = P.LAB + '/c5_%s' % tag
    F01.save_gray(d, pre + '_prof.exr', True); F01.save_gray(rel, pre + '_relevo.exr', True)
    df = F09.fundo(d); F01.save_gray(df * X['fundo_rec'], pre + '_fundo.exr', True)
    X['_prof'] = (d, df * X['fundo_rec'], near, far, dn)   # para o desfoque so no fundo (c5_lente)
    cor = F09.fundo_cor(rgb, d, df); ci = bpy.data.images.new('c5cor', cor.shape[1], cor.shape[0]); px = np.ones(cor.shape[:2] + (4,), np.float32); px[..., :3] = cor
    ci.pixels.foreach_set(px.ravel()); ci.filepath_raw = pre + '_fundo_cor.png'; ci.file_format = 'PNG'; ci.save(); bpy.data.images.remove(ci)
    mat = P.TEMA['foto']; sensor = cam.data.sensor_width
    fb = G.add_foto3d(sc, M.copy(), pre + '_fundo_cor.png', pre + '_fundo.exr', near, far, lens_src, sensor, res=X['grade'] // 2,
                      name='C5_Foto_fundo', detail_path=pre + '_relevo.exr', mat=mat, **{'Suavizar': X['suavizar']})
    ff = G.add_foto3d(sc, M.copy(), foto, pre + '_prof.exr', near, far, lens_src, sensor, res=X['grade'],
                      name='C5_Foto_frente', detail_path=pre + '_relevo.exr', mat=dict(mat, suave=X['suave']), **{'Suavizar': X['suavizar'], 'Relevo': X['relevo']})
    for o in (fb, ff):   # 'spec' = reflexo especular da foto sob as nossas luzes (0 = sem brilho de plastico)
        for nt in [m.default_value.node_tree for m in o.modifiers[0].node_group.interface.items_tree if m.name == 'Material']:
            for n in nt.nodes:
                if n.type == 'BSDF_PRINCIPLED' and 'spec' in X:
                    n.inputs['Specular IOR Level'].default_value = X['spec']; n.inputs['Roughness'].default_value = 1.0
    return [fb, ff], dict(dist=round(dn, 2), perto=round(near, 2), longe=round(far, 1), lente_foto=round(lens_src, 1), giro_centro=tuple(round(g, 1) for g in giro))


def seguidor(sc, P, cam, fotos, nf):
    """A foto acompanha fol do giro/lateral da camera e fol_frente do avanco: a camera ENTRA na foto (c3_dentro iter17)."""
    X = P.CENA; emp = bpy.data.objects.new('C5_Foto_seguidor', None); sc.collection.objects.link(emp)
    for o in fotos: o.parent = emp
    sc.frame_set(1); C0 = cam.matrix_world.copy(); l0, q0, _ = C0.decompose(); C0i = C0.inverted(); emp.rotation_mode = 'QUATERNION'
    fw = (q0 @ Vector((0, 0, -1))).normalized()
    for f in range(1, nf + 1):
        sc.frame_set(f); lf, qf, _ = cam.matrix_world.decompose(); dl = lf - l0; ax = fw * dl.dot(fw)
        emp.matrix_world = Matrix.LocRotScale(l0 + ax * X['fol_frente'] + (dl - ax) * X['fol'], q0.slerp(qf, X.get('fol_giro', X['fol'])), None) @ C0i
        emp.keyframe_insert('location', frame=f); emp.keyframe_insert('rotation_quaternion', frame=f)
    return emp
