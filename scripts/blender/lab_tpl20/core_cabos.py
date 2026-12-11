# TPL20 - cabos tecnicos realistas (feixes com caimento de catenaria, trancados em abracadeiras, conectores metalicos, fio de LED).
# Decisao (usuario/coordenador 12-10): o gerador e PROCEDURAL proprio (sem addon em tempo de execucao, nem na autoria);
# o Tech Cables (GPL) so entra se o procedural nao chegar ao nivel -> ver docs/sessions/2026-12-10_TPL20_cabos_texturas.md.
# Contrato:
#   conjuntos()                         -> lista de nomes
#   cabos(nome, loc, rot, esc, semente_material, comp=None, led=None) -> [objetos]   (runtime; usa o ativo .blend se existir,
#                                          senao constroi na hora = fallback procedural; materiais SEMPRE nossos)
#   gera_cabos(nome, semente)           -> grava assets/tpl20/cabos/<nome>.blend (so malha + nomes de material)  [autoria]
# Frame local: Y = eixo longo (profundidade da cena), X lateral, Z para cima. loc/rot/esc posicionam o conjunto inteiro.
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import tpl_params as C
import tpl_core as K

DIR_ATIVOS = C.ROOT + '/assets/tpl20/cabos'
COL = 'cabos'


# ---------------------------------------------------------------- materiais (nossos)
def mat_borracha(nome='cabo_borracha', semente=0.0):
    """PVC/borracha escura: base quase preta com variacao por cabo (Object Info > Random), rugosidade 0.28-0.55 por ruido,
    microrelevo fino, brilho especular fino (coat) - nunca plastico liso."""
    m = bpy.data.materials.get(nome)
    if m:
        return m
    m = K.pbr(nome, (0.01, 0.01, 0.011), 0.0, 0.42)
    nt = m.node_tree; L = nt.links.new; b = nt.nodes['Principled BSDF']
    oi = K._no(m, 'ShaderNodeObjectInfo')
    fr = K._no(m, 'ShaderNodeMath'); fr.operation = 'ADD'; fr.inputs[1].default_value = semente
    fc = K._no(m, 'ShaderNodeMath'); fc.operation = 'FRACT'
    L(oi.outputs['Random'], fr.inputs[0]); L(fr.outputs[0], fc.inputs[0])
    cr = K._no(m, 'ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'CONSTANT'
    cores = [(0.0, (0.009, 0.009, 0.010)), (0.38, (0.022, 0.023, 0.026)), (0.62, (0.012, 0.016, 0.030)),
             (0.80, (0.030, 0.012, 0.011)), (0.92, (0.060, 0.032, 0.008))]
    el = cr.color_ramp.elements
    el[0].position, el[0].color = cores[0][0], (*cores[0][1], 1)
    el[1].position, el[1].color = cores[1][0], (*cores[1][1], 1)
    for p, c in cores[2:]:
        e = el.new(p); e.color = (*c, 1)
    L(fc.outputs[0], cr.inputs['Fac']); L(cr.outputs['Color'], b.inputs['Base Color'])
    tc = K._no(m, 'ShaderNodeTexCoord')
    ns = K._no(m, 'ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 9.0; ns.inputs['Detail'].default_value = 6.0
    rp = K._no(m, 'ShaderNodeMapRange'); rp.inputs['To Min'].default_value = 0.28; rp.inputs['To Max'].default_value = 0.58
    n2 = K._no(m, 'ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 420.0; n2.inputs['Detail'].default_value = 3.0
    bp = K._no(m, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.12; bp.inputs['Distance'].default_value = 0.0006
    L(tc.outputs['Object'], ns.inputs['Vector']); L(tc.outputs['Object'], n2.inputs['Vector'])
    L(ns.outputs['Fac'], rp.inputs['Value']); L(rp.outputs['Result'], b.inputs['Roughness'])
    L(n2.outputs['Fac'], bp.inputs['Height']); L(bp.outputs['Normal'], b.inputs['Normal'])
    for k, v in (('Coat Weight', 0.22), ('Coat Roughness', 0.18), ('Specular IOR Level', 0.6)):
        if k in b.inputs:
            b.inputs[k].default_value = v
    return m


def mat_metal(nome='cabo_metal'):
    m = bpy.data.materials.get(nome)
    if m:
        return m
    try:
        import core_texturas as T
        m = T.metal_sujo(nome, (0.30, 0.31, 0.33), 0.38, 1.1, 0.7)
    except Exception:
        m = None
    return m or K.metal_escovado(nome, (0.30, 0.31, 0.33), 0.36, 40.0)


# ---------------------------------------------------------------- geometria: curvas -> malha
def _curva_malha(nome, pts, raio, mat, col, res=3, lados_extra=0):
    """Polilinha com bevel circular -> malha (objeto). pts: lista de Vector (local)."""
    cu = bpy.data.curves.new(nome, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = raio, res, True
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, v in zip(sp.points, pts):
        p.co = (v.x, v.y, v.z, 1.0)
    o = bpy.data.objects.new(nome, cu); K.colecao(col).objects.link(o)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    me.materials.clear(); me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    bpy.data.objects.remove(o); bpy.data.curves.remove(cu)
    return me


def _suave(pts, n):
    """Reamostra uma polilinha de controle em n pontos (Catmull-Rom centripeta simplificada)."""
    out = []
    P = [pts[0]] + list(pts) + [pts[-1]]
    m = len(pts) - 1
    for i in range(n):
        u = i / (n - 1) * m
        k = min(int(u), m - 1); t = u - k
        p0, p1, p2, p3 = P[k], P[k + 1], P[k + 2], P[k + 3]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    return out


def catenaria(a, b, caida, n=40):
    """a->b com caimento `caida` (m) no meio (parabola ~ catenaria para vaos curtos)."""
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, i / (n - 1)) - Vector((0, 0, 4 * caida * (i / (n - 1)) * (1 - i / (n - 1)))) for i in range(n)]


def _quadro(centro):
    """Frames (tangente, u, v) ao longo de uma polilinha; u=lateral (~X), v=ortogonal (~Z)."""
    fr = []
    for i, p in enumerate(centro):
        t = (centro[min(i + 1, len(centro) - 1)] - centro[max(i - 1, 0)]).normalized()
        ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        u = t.cross(ref).normalized(); v = u.cross(t).normalized()
        fr.append((t, u, v))
    return fr


def feixe(centro, n, r, rnd, torcao=0.15, folga=1.06, jit=0.15):
    """n cabos (raio ~r, variacao +-25%) empacotados em volta de uma linha central, com torcao suave e jitter.
    -> lista de (pontos, raio). Empacotamento: centro + aneis concentricos."""
    fr = _quadro(centro)
    slots, ring, cont = [(0.0, 0.0)], 1, 1
    while len(slots) < n:
        k = 6 * ring
        for j in range(k):
            a = 2 * math.pi * j / k + rnd.uniform(-0.1, 0.1)
            slots.append((ring * 2 * r * folga * math.cos(a), ring * 2 * r * folga * math.sin(a)))
        ring += 1
    rnd.shuffle(slots)
    cabos_ = []
    for s in range(n):
        ou, ov = slots[s]
        rr = r * rnd.uniform(0.78, 1.25)
        ph, fq = rnd.uniform(0, 6.28), rnd.uniform(0.6, 1.6)
        pts = []
        for i, (p, (t, u, v)) in enumerate(zip(centro, fr)):
            ang = torcao * i / max(len(centro) - 1, 1) * 6.28 * 3
            cu_, sn = math.cos(ang), math.sin(ang)
            du = ou * cu_ - ov * sn + jit * r * math.sin(i * 0.22 * fq + ph)
            dv = ou * sn + ov * cu_ + jit * r * math.cos(i * 0.19 * fq + ph * 1.3)
            pts.append(p + u * du + v * dv)
        cabos_.append((pts, rr))
    return cabos_


def _anel_bm(bm, c, t, u, v, raio, larg, esp=0.012, seg=14):
    """Abracadeira: anel (tubo curto) em volta do feixe + parafuso."""
    m = Matrix((u, v, t)).transposed().to_4x4()           # colunas u,v,t -> eixo Z local = t
    m.translation = c
    bmesh.ops.create_cone(bm, cap_ends=False, segments=seg, radius1=raio + esp, radius2=raio + esp, depth=larg, matrix=m)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=esp * 1.6, radius2=esp * 1.6, depth=esp * 2.2,
                          matrix=Matrix.Translation(c + u * (raio + esp * 1.5)) @ m.to_3x3().to_4x4())


def _cx_bm(bm, p, t, raio):
    """Conector no fim do cabo: corpo cilindrico metalico + colar."""
    z = t.normalized()
    q = z.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=raio * 1.55, radius2=raio * 1.55, depth=raio * 5.0, matrix=Matrix.Translation(p) @ q)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=raio * 1.25, radius2=raio * 1.9, depth=raio * 1.6,
                          matrix=Matrix.Translation(p - z * raio * 3.0) @ q)


# ---------------------------------------------------------------- conjuntos (cada um devolve centros + params)
def _c_feixe_teto(rnd, comp):
    """Feixe suspenso sobre o palco/teto: vaos de ~4 m com caimento, pendurais a cada vao, 10 cabos + fio de LED."""
    vao = 4.0; nv = max(int(comp / vao), 1); cent = []
    for k in range(nv):
        seg = catenaria((0, k * vao, 0), (0, (k + 1) * vao, 0), rnd.uniform(0.14, 0.26), 16)
        cent += seg if k == 0 else seg[1:]
    return dict(centros=[cent], n=10, r=0.022, grampos=[(i * vao) for i in range(nv + 1)], led=True, pend=0.5)


def _c_parede_corredor(rnd, comp):
    """Cabos em parede: 3 feixes paralelos (alturas diferentes) com caimento entre suportes de 1,6 m."""
    vao = 1.6; nv = max(int(comp / vao), 1); cs = []
    for z in (0.0, 0.17, 0.36):
        cent = []
        for k in range(nv):
            seg = catenaria((0, k * vao, z), (0, (k + 1) * vao, z), rnd.uniform(0.03, 0.07), 8)
            cent += seg if k == 0 else seg[1:]
        cs.append(cent)
    return dict(centros=cs, n=4, r=0.017, grampos=[i * vao for i in range(nv + 1)], led=False, pend=0.0)


def _c_bandeja(rnd, comp):
    """Bandeja de cabos (trilhos + travessas metalicas) com ~14 cabos soltos serpenteando dentro."""
    n = max(int(comp / 0.9), 4); cent = []
    for i in range(n * 3):
        s = i / (n * 3 - 1) * comp
        cent.append(Vector((0.05 * math.sin(s * 0.9), s, 0.0)))
    return dict(centros=[cent], n=14, r=0.019, grampos=[], led=False, bandeja=(0.44, 0.09), pend=0.0, jit=0.7, folga=1.5)


def _c_ponte(rnd, comp):
    """Ponte entre torres: 3 feixes grossos com caimento grande em vao unico, grampos a cada 1,4 m."""
    cs = []
    for dx in (-0.12, 0.0, 0.12):
        cs.append(catenaria((dx, 0, dx * 0.5), (dx, comp, dx * 0.5 + 0.05), comp * 0.085, 60))
    return dict(centros=cs, n=6, r=0.024, grampos=[i * 1.4 for i in range(int(comp / 1.4) + 1)], led=True, pend=0.0, pos_grampo_cat=True)


def _c_descida(rnd, comp):
    """Cabos descendo (comp = altura) ate a plateia: feixes verticais que terminam em laco enrolado no piso."""
    cs, laco = [], []
    for k in range(4):
        x0, y0 = rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25)
        pts = [Vector((x0 + 0.03 * math.sin(i * 0.4 + k), y0 + 0.03 * math.cos(i * 0.3 + k), comp - comp * i / 29)) for i in range(30)]
        # laco no piso
        cx, cy = x0 + rnd.uniform(0.6, 1.1) * rnd.choice((-1, 1)), y0 + rnd.uniform(0.6, 1.1) * rnd.choice((-1, 1))
        a0 = math.atan2(y0 - cy, x0 - cx)
        for j in range(1, 46):
            a = a0 + j * 0.2; rr = math.hypot(x0 - cx, y0 - cy) * (1 - j / 60)
            pts.append(Vector((cx + rr * math.cos(a), cy + rr * math.sin(a), 0.02 + 0.015 * (j % 6 > 3))))
        cs.append(_suave(pts, 90))
    return dict(centros=cs, n=5, r=0.02, grampos=[], led=False, pend=0.0, vert=True, grampos_z=[comp * f for f in (0.2, 0.5, 0.8)])


def _c_chicote_piso(rnd, comp):
    """Chicote junto ao piso: feixe sinuoso (S) com derivacao, fita/abracadeira a cada ~1,8 m, bem rente ao chao."""
    n = int(comp / 0.7) + 2; ctr = []
    for i in range(n):
        s = i / (n - 1) * comp
        ctr.append(Vector((0.55 * math.sin(s * 0.42) + 0.15 * math.sin(s * 1.3), s, 0.03)))
    cent = _suave(ctr, n * 3)
    ram = _suave([cent[len(cent) // 3], cent[len(cent) // 3] + Vector((0.5, 0.5, 0)), cent[len(cent) // 3] + Vector((1.5, 0.7, 0.0))], 14)
    return dict(centros=[cent, ram], n=8, r=0.021, grampos=[i * 1.8 for i in range(int(comp / 1.8) + 1)], led=False, pend=0.0, n2=3)


def _c_coluna(rnd, comp):
    """Cabos subindo uma coluna/torre (comp = altura): 2 feixes verticais com leve torcao e grampos a cada 1 m."""
    cs = []
    for dx in (-0.06, 0.07):
        cs.append([Vector((dx + 0.01 * math.sin(i * 0.5), 0.0 + 0.015 * math.cos(i * 0.4), comp * i / 39)) for i in range(40)])
    return dict(centros=cs, n=5, r=0.016, grampos=[], led=True, pend=0.0, vert=True, grampos_z=[comp * i / max(int(comp), 1) for i in range(int(comp) + 1)])


CONJUNTOS = {
    'feixe_teto': (_c_feixe_teto, 24.0), 'parede_corredor': (_c_parede_corredor, 30.0), 'bandeja': (_c_bandeja, 14.0),
    'ponte_torres': (_c_ponte, 12.0), 'descida_plateia': (_c_descida, 8.0), 'chicote_piso': (_c_chicote_piso, 14.0),
    'coluna': (_c_coluna, 6.0),
}


def conjuntos():
    return list(CONJUNTOS)


# ---------------------------------------------------------------- montagem
def _montar(nome, semente=1, comp=None, led=None, col=COL):
    """Constroi o conjunto SEM material de cena (usa os materiais nossos). -> (objetos, escala_led)"""
    fn, comp0 = CONJUNTOS[nome]
    comp = comp or comp0
    rnd = random.Random(semente * 97 + sum(map(ord, nome)))
    d = fn(rnd, comp)
    bor, met = mat_borracha(), mat_metal()
    objs = []
    t_ref = None
    for ci, cent in enumerate(d['centros']):
        n = d.get('n2', d['n']) if ci > 0 else d['n']
        cs = feixe(cent, n, d['r'], rnd, torcao=d.get('torc', 0.15), folga=d.get('folga', 1.06), jit=d.get('jit', 0.15))
        for k, (pts, rr) in enumerate(cs):
            objs.append(K.obj('cabo_%s_%d_%02d' % (nome, ci, k), _curva_malha('c', pts, rr, bor, col), col))
        # conectores nas pontas (so nos feixes sem laco/derivacao)
        bm = bmesh.new()
        for pts, rr in cs[: max(2, len(cs) // 2)]:
            for a, b in ((pts[0], pts[1]), (pts[-1], pts[-2])):
                if d.get('vert'):
                    continue
                _cx_bm(bm, a, (a - b), rr)
        if len(bm.verts):
            me = bpy.data.meshes.new('conectores'); bm.to_mesh(me); me.materials.append(met)
            for p in me.polygons:
                p.use_smooth = True
            objs.append(K.obj('conectores_%s_%d' % (nome, ci), me, col))
        bm.free()
        # abracadeiras / pendurais
        fr = _quadro(cent)
        bm = bmesh.new()
        nr = 0 if n <= 1 else 1 if n <= 7 else 2 if n <= 19 else 3
        raio_f = (nr * 2 * d['r'] * d.get('folga', 1.06) + 1.45 * d['r']) * (1 + 0.3 * d.get('jit', 0.15))
        idx = []
        if d.get('grampos'):
            for y in d['grampos']:
                idx.append(min(range(len(cent)), key=lambda i: abs(cent[i].y - y)))
        if d.get('grampos_z'):
            for z in d['grampos_z']:
                idx.append(min(range(len(cent)), key=lambda i: abs(cent[i].z - z)))
        for i in idx:
            t, u, v = fr[i]
            _anel_bm(bm, cent[i], t, u, v, raio_f, d['r'] * 3.0)
            if d.get('pend'):                                   # pendural vertical ate o teto/estrutura
                bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.008, radius2=0.008, depth=d['pend'],
                                      matrix=Matrix.Translation(cent[i] + Vector((0, 0, raio_f + d['pend'] / 2))))
        if d.get('bandeja') and ci == 0:
            w, h = d['bandeja']
            for sx in (-w / 2, w / 2):                           # trilhos laterais (altura h) sobre o fundo em z=-0.17
                bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx, comp / 2, -0.17 + h / 2)) @ Matrix.Diagonal((0.025, comp, h, 1)))
            for y in [i * 0.45 for i in range(int(comp / 0.45) + 1)]:   # travessas
                bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, y, -0.18)) @ Matrix.Diagonal((w + 0.05, 0.035, 0.02, 1)))
        if len(bm.verts):
            me = bpy.data.meshes.new('ferragem'); bm.to_mesh(me); me.materials.append(met)
            for p in me.polygons:
                p.use_smooth = True
            o = K.obj('ferragem_%s_%d' % (nome, ci), me, col, bevel=0.003)
            objs.append(o)
        bm.free()
    # fio de LED: segmentos com material proprio (sequencia pela onda)
    if d.get('led') and led:
        cor, nseg = led if isinstance(led, tuple) else (led, 8)
        cent = d['centros'][0]
        fr = _quadro(cent)
        passo = max(len(cent) // nseg, 2)
        r_led = d['r'] * 0.42
        dl = d['r'] * 3.2                                       # fio externo, colado ao feixe
        for s in range(nseg):
            i0, i1 = s * passo, min((s + 1) * passo + 1, len(cent))
            if i1 - i0 < 2:
                break
            pts = [cent[i] + fr[i][2] * dl for i in range(i0, i1)]
            mt = K.led_seq('led_cabo_%s_%02d' % (nome, s), cor, s, nseg, ganho=8.0, larg=1.8)
            objs.append(K.obj('led_cabo_%s_%02d' % (nome, s), _curva_malha('l', pts, r_led, mt, col, 2), col))
    return objs


def _alinhar_materiais(objs, semente):
    """Materiais do ativo -> nossos (por nome), para trocar a semente/tema sem editar o ativo."""
    bor, met = mat_borracha(semente=semente), mat_metal()
    for o in objs:
        if o.type != 'MESH':
            continue
        for i, s in enumerate(o.material_slots):
            if s.material and s.material.name.startswith('cabo_borracha'):
                s.material = bor
            elif s.material and (s.material.name.startswith('cabo_metal')):
                s.material = met


def cabos(nome, loc=(0, 0, 0), rot=(0, 0, 0), esc=(1, 1, 1), semente_material=0.0, comp=None, led=None, semente=1):
    """RUNTIME. Conjunto de cabos posicionado. Usa o ativo salvo se existir e `comp` for o padrao; senao monta proceduralmente.
    Retorna [empty_raiz, objetos...]."""
    if isinstance(esc, (int, float)):
        esc = (esc,) * 3
    mat_borracha(semente=semente_material)
    objs = None
    p = '%s/%s.blend' % (DIR_ATIVOS, nome)
    if comp is None and not led and os.path.exists(p):
        antes = set(bpy.data.objects)
        with bpy.data.libraries.load(p, link=False) as (src, dst):
            dst.objects = list(src.objects)
        objs = [o for o in dst.objects if o is not None]
        for o in objs:
            K.colecao(COL).objects.link(o)
        _alinhar_materiais(objs, semente_material)
    if objs is None:
        objs = _montar(nome, semente, comp, led)
    raiz = bpy.data.objects.new('cabos_' + nome, None)
    K.colecao(COL).objects.link(raiz)
    raiz.location, raiz.rotation_euler, raiz.scale = loc, rot, esc
    for o in objs:
        o.parent = raiz
    return [raiz] + objs


def gera_cabos(nome, semente=1):
    """AUTORIA: monta o conjunto (procedural) e grava assets/tpl20/cabos/<nome>.blend com SO malhas + materiais simples."""
    os.makedirs(DIR_ATIVOS, exist_ok=True)
    objs = _montar(nome, semente, None, None, col='ativo')
    ph = {'cabo_borracha': K.pbr('cabo_borracha.ativo', (0.012, 0.012, 0.014), 0.0, 0.42),      # materiais SIMPLES no ativo;
          'cabo_metal': K.pbr('cabo_metal.ativo', (0.3, 0.31, 0.33), 0.9, 0.38)}                # o runtime troca pelos nossos
    for o in objs:
        for s in o.material_slots:
            if s.material:
                s.material = ph['cabo_borracha' if s.material.name.startswith('cabo_borracha') else 'cabo_metal']
    caminho = '%s/%s.blend' % (DIR_ATIVOS, nome)
    bpy.data.libraries.write(caminho, set(objs), fake_user=True, compress=True)
    return caminho, len(objs)
