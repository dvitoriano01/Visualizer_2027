# C3 / 10 — ANEL DE ENERGIA no lugar do portal octogonal fraturado do T1 (feedback do usuario 2026-12-06: "esta pesando
# muito a cena"; pediu algo mais delicado, menor, raios ou anel de energia). EXPERIMENT.
# Aro fino emissivo + aro externo mais fraco, menores que o portal. Reagem ao MESMO sinal dos fragmentos, lido das chaves ja
# assadas (deslocamento medio das pecas = contratempo x mid + abertura do drop/secao): nada novo no analisador e trocar o audio
# continua valendo (regra 7). Os fragmentos so sao escondidos (o .blend original do T1 nao muda).
import bpy, math, numpy as np

A = dict(raio_frac=0.55,          # raio do aro / raio medio do portal
         espessura=0.03, segs=(160, 10), cor=(1.0, 0.55, 0.22),
         brilho=5.0, brilho_ganho=2.5,  # emissao = brilho x (0,5 + ganho x sinal)
         abre=0.45,                # iter14: 0,9 dominava o plano final. Escala extra no pico do sinal (drop: o aro se abre como onda)
         ext_raio=1.22, ext_esp=0.6, ext_brilho=0.3, ext_atraso=3,   # aro externo: mais largo, mais fino, mais fraco, atrasado (quadros)
         suave=2,                  # media movel do sinal (quadros)
         luz_w=900.0,               # iter17: luz do aro (W x (0,3 + ganho x sinal)); 0 = sem luz
         compensa=1.0,             # iter15: 1 = o aro mantem o tamanho aparente do plano geral quando a camera chega perto
         no_nucleo=True)           # iter12b: aro na PROFUNDIDADE do nucleo (no plano do portal ele descentrava nos planos fechados por paralaxe)


def _mat(nome, cor):
    m = bpy.data.materials.new(nome); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'OBJECT'; at.attribute_name = 'glow'
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = cor + (1.0,)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(at.outputs['Fac'], em.inputs['Strength']); nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    return m


def aplica(sc, col_frag='T1_Fraturas'):
    """Cria os aros no centro do portal, assa escala/brilho por quadro e devolve o relatorio. Chamar ANTES de esconder as fraturas."""
    frags = list(bpy.data.collections[col_frag].all_objects); f0, f1 = sc.frame_start, sc.frame_end
    sc.frame_set(f0); p0 = np.array([tuple(o.matrix_world.translation) for o in frags])
    cen = p0.mean(0); r_med = float(np.median(np.hypot(p0[:, 0] - cen[0], p0[:, 2] - cen[2])))   # portal no plano XZ (tunel em Y)
    sig, ap = [], []   # ap: tamanho aparente relativo (lente / distancia ao nucleo) -> o aro nao cresce nos planos fechados
    nob = bpy.data.objects['T1_Nucleo']
    for f in range(f0, f1 + 1):
        sc.frame_set(f); p = np.array([tuple(o.matrix_world.translation) for o in frags]); sig.append(float(np.linalg.norm(p - p0, axis=1).mean()))
        ap.append(sc.camera.data.lens / (nob.matrix_world.translation - sc.camera.matrix_world.translation).length)
    ap = np.array(ap) / ap[0]
    s = np.array(sig); k = 2 * A['suave'] + 1; s = np.convolve(np.pad(s, A['suave'], mode='edge'), np.ones(k) / k, 'valid')
    s = np.clip(s / (s.max() + 1e-9), 0, 1)
    r = A['raio_frac'] * r_med
    if A['no_nucleo']:   # mesmo tamanho aparente no plano geral, centro = nucleo
        cpos = np.array(tuple(sc.camera.matrix_world.translation)); nuc = np.array(tuple(bpy.data.objects['T1_Nucleo'].matrix_world.translation))
        r *= np.linalg.norm(nuc - cpos) / np.linalg.norm(cen - cpos); cen = nuc
    out = []
    for nome, rr, esp, br, atr in (('C3_Anel', r, A['espessura'], 1.0, 0), ('C3_Anel_ext', r * A['ext_raio'], A['espessura'] * A['ext_esp'], A['ext_brilho'], A['ext_atraso'])):
        bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=esp, major_segments=A['segs'][0], minor_segments=A['segs'][1],
                                         location=tuple(cen), rotation=(math.pi / 2, 0, 0))
        o = bpy.context.object; o.name = nome; o.data.materials.append(_mat(nome + '_mat', A['cor'])); o.visible_shadow = False
        o['glow'] = 0.0; sa = np.concatenate([np.full(atr, s[0]), s])[:len(s)]
        for i, f in enumerate(range(f0, f1 + 1)):
            v = (1.0 + A['abre'] * sa[i]) / max(1.0, ap[i]) ** A['compensa']; o.scale = (v, v, v); o.keyframe_insert('scale', frame=f)
            o['glow'] = A['brilho'] * br * (0.5 + A['brilho_ganho'] * sa[i]); o.keyframe_insert('["glow"]', frame=f)
        out.append(o)
    if A['luz_w'] > 0:   # iter17: o aro tambem ILUMINA a foto (pulso nas batidas acende chao e paredes)
        ld = bpy.data.lights.new('C3_Anel_luz', 'POINT'); ld.color = A['cor']; ld.shadow_soft_size = r * 0.6
        lo = bpy.data.objects.new('C3_Anel_luz', ld); sc.collection.objects.link(lo); lo.location = tuple(cen)
        for i, f in enumerate(range(f0, f1 + 1)):
            ld.energy = A['luz_w'] * (0.3 + A['brilho_ganho'] * s[i]); ld.keyframe_insert('energy', frame=f)
        out.append(lo)
    sc.frame_set(f0)
    return out, 'anel r %.2f m (portal %.2f m), sinal medio %.2f' % (r, r_med, float(s.mean()))
