# E6 — Nucleo esferico + anel segmentado + solo (EXPERIMENT, Visualizer_2027)
# Tecnica (ver docs/TECNICAS_PROCEDURAIS.md T-09..T-13): gatilhos kick/snare -> verbos de reacao.
#   nucleo: scale_punch + shake + light_pulse (grave/kick)   anel: open no snare (em direcao a camera), close no kick
# Uso: blender -b --factory-startup --python build_e6.py -- <saida.blend> [score|audio]
# Tudo e script; nenhum valor solto: PARAMS e THEME no topo, expostos como custom props em 'E6_Params'.
import bpy, bmesh, math, random, json, os, sys
from mathutils import Vector, Matrix, Euler

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = ARGS[0] if ARGS else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'E6_SphereRing_01.blend')
SOURCE = ARGS[1] if len(ARGS) > 1 else 'score'          # 'score' (particao sintetica) ou 'audio' (JSON de analise)
AUDIO_JSON = 'C:/Projetos/SpaceAndTime/assets/audio/snap_rhythm_test_analise.json'   # somente leitura (Space & Time)
SWEET_KS = 'F:/Projetos_2/Visualizer_2027/assets/audio/sweet_disposition_kicksnare.json'   # detector proprio (scripts/audio)
SWEET_LEADS = 'C:/Projetos/SpaceAndTime/assets/audio/sweet_disposition_analise.json'   # leads/riffs (somente leitura)
CLIP_START = float(ARGS[2]) if len(ARGS) > 2 else 0.0      # segundo inicial do trecho (fonte sweet)

# ---------------------------------------------------------------- parametros
FPS, BPM = 30, 128.0
NF = int(ARGS[3]) if len(ARGS) > 3 else 120
THEME = dict(hot=(1.0, 0.04, 0.015), ambient=(0.10, 0.55, 0.48), ground=(0.035, 0.10, 0.09), seg=(0.55, 0.62, 0.60))
PARAMS = dict(
    sphere_punch=0.22,     # escala extra no kick/grave
    shake_amp=0.07,        # tremor (m) no kick
    push_radial=2.0,       # pedra solta: afastamento maximo do nucleo (m) por unidade de impulso
    tumble=1.5,            # pedra solta: giro maximo (rad) com o empurrao
    push_scale=0.12,       # inchaco da pedra com a amplitude
    drift_amp=0.07,        # flutuacao ociosa (m): pedras nunca ficam paradas
    energy_base=0.12, energy_gain=7.0,     # veios de energia: emissao base + ganho*amplitude do empurrao
    light_base=900.0, light_gain=9000.0,   # luz quente (W): base + ganho*grave
    rim_base=2.0, rim_gain=14.0,           # emissivo da borda
    riff_lift=0.45,        # riff de teclado: elevacao do segmento (m, eixo do anel)
    riff_scale=0.30,       # riff: aumento de escala do segmento
)
N_SEG, RING_R, RING_TILT_DEG = 28, 2.15, 45.0
SPHERE_R, SPHERE_Z = 1.0, 1.9
KDEC, SDEC, BUCKETS, BUCKET_DELAY = 0.78, 0.84, 6, 2
SPRING_HZ, SPRING_ZETA = 1.7, 0.80          # mola amortecida: frequencia natural e amortecimento (<1 = vai e volta, com overshoot)
IMP_KICK, IMP_SNARE = 1.0, 0.7              # amplitude do empurrao (kick forte, snare medio)
CAM_LOC, CAM_TARGET, CAM_LENS = (0.0, -4.4, 0.7), (0.0, 0.0, 0.6), 20.0

# ---------------------------------------------------------------- sinais (gatilhos)
def score_events():
    """Particao sintetica (T-01): kick nas batidas 0,2 (+ sincope 3.5), snare nas batidas 1,3 de cada compasso."""
    beat_f = FPS * 60.0 / BPM
    kicks, snares = {}, {}
    for b in range(0, 10):
        pos = b % 4
        f = 1 + int(round(b * beat_f))
        if pos in (0, 2): kicks[f] = 1.0
        if pos == 1 or pos == 3: snares[f] = 1.0
        if pos == 3:
            kicks[1 + int(round((b + 0.5) * beat_f))] = 0.7
    return kicks, snares

def audio_events(path):
    """Fonte alternativa: onsets por faixa do JSON de analise (graves -> kick; medios+agudos coincidentes -> snare). Heuristica nao validada."""
    j = json.load(open(path, encoding='utf-8')); k = float(j['fps']) / FPS
    o = j['onsets_por_faixa']; ag = {x['frame'] for x in o['agudos']}
    kicks = {1 + int(x['frame'] / k): min(1.0, x['forca']) for x in o['graves'] if x['forca'] > 0.6 and x['frame'] / k < NF}
    snares = {1 + int(x['frame'] / k): 1.0 for x in o['medios'] if x['forca'] > 0.6 and any((x['frame'] + d) in ag for d in (-1, 0, 1)) and x['frame'] / k < NF}
    return kicks, snares

def sweet_events():
    """Fonte 'sweet': kick/snare do detector proprio + riffs de teclado (leads com nota) do JSON do Space & Time; trecho [CLIP_START, +NF/FPS)."""
    j = json.load(open(SWEET_KS, encoding='utf-8')); fr = lambda t: 1 + int(round((t - CLIP_START) * FPS))
    ok = lambda f: 1 <= f <= NF
    kicks = {fr(x['t']): x['f'] for x in j['kicks'] if ok(fr(x['t']))}
    snares = {fr(x['t']): x['f'] for x in j['snares'] if ok(fr(x['t']))}
    L = json.load(open(SWEET_LEADS, encoding='utf-8'))['leads']
    riffs = [(fr(x['t']), int(round(x['nota_midi'])) % 12, min(1.0, 0.5 + 0.5 * x['forca'])) for x in L if x.get('nota_midi') and ok(fr(x['t']))]
    return kicks, snares, riffs

def envelopes(kicks, snares):
    kick = [0.0] * (NF + 2); snare = [0.0] * (NF + 2); bass = [0.0] * (NF + 2)
    kv = sv = bv = 0.0
    for f in range(1, NF + 2):
        kv = max(kv * KDEC, kicks.get(f, 0.0)); sv = max(sv * SDEC, snares.get(f, 0.0)); bv += (kv - bv) * 0.4
        kick[f], snare[f], bass[f] = kv, sv, bv
    return kick, snare, bass

# ---------------------------------------------------------------- helpers
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try: sc.render.engine = eng; break
    except Exception: pass
try: sc.view_settings.view_transform = 'Khronos PBR Neutral'
except Exception: pass
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'

def coll(name):
    c = bpy.data.collections.new(name); sc.collection.children.link(c); return c
C_AUDIO, C_CORE, C_RING, C_ENV = coll('Audio'), coll('Core'), coll('Ring'), coll('Env')

def add_obj(name, data, col):
    o = bpy.data.objects.new(name, data); col.objects.link(o); return o

def f5(x): return '(%.5f)' % x

def add_driver(owner, path, idx, expr, varmap):
    fc = owner.driver_add(path, idx) if idx is not None else owner.driver_add(path)
    d = fc.driver; d.type = 'SCRIPTED'; d.expression = expr
    for name, (idb, dp) in varmap.items():
        v = d.variables.new(); v.name = name; v.type = 'SINGLE_PROP'; v.targets[0].id = idb; v.targets[0].data_path = dp
    return fc

def mat(name, base, metal, rough, emis=None, strength=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if emis: b.inputs['Emission Color'].default_value = (*emis, 1); b.inputs['Emission Strength'].default_value = strength
    return m

# ---------------------------------------------------------------- controlador de sinais (contrato AUDIO_BANDS)
riffs = []
if SOURCE == 'sweet': kicks, snares, riffs = sweet_events()
else: kicks, snares = score_events() if SOURCE == 'score' else audio_events(AUDIO_JSON)
kick, snare, bass = envelopes(kicks, snares)
ctrl = add_obj('AUDIO_BANDS', None, C_AUDIO)
chan = {'kick': kick, 'snare': snare, 'bass_s': bass}
RDEC = 0.72                                    # decaimento do riff (por quadro)
for pc in range(12):                           # um canal por classe de altura (nota mod 12)
    ev = {f: v for f, p, v in riffs if p == pc}; arr = [0.0] * (NF + 2); rv = 0.0
    for f in range(1, NF + 2): rv = max(rv * RDEC, ev.get(f, 0.0)); arr[f] = rv
    chan['riff_pc%d' % pc] = arr
def spring(imp, hz=None, zeta=None):
    """Resposta quase criticamente amortecida (volta suave, sem oscilar). Normalizada: um impulso unitario tem pico 1.0."""
    hz = hz or SPRING_HZ; zeta = zeta or SPRING_ZETA
    def run(impulses):
        w = 2 * math.pi * hz; dt = 1.0 / (FPS * 4); x = v = 0.0; out = [0.0] * (NF + 2)
        for f in range(1, NF + 2):
            v += w * impulses.get(f, 0.0)
            for _ in range(4):
                v += (-w * w * x - 2 * zeta * w * v) * dt; x += v * dt
            out[f] = x
        return out
    return run
_unit = spring(None)({1: 1.0}); P0 = max(_unit)
ROCK = []                                              # parametros PROPRIOS de cada pedra (solta, independente)
for i in range(N_SEG):
    rr = random.Random(101 + i)
    ROCK.append(dict(delay=rr.randint(0, 7), amp=rr.uniform(0.55, 1.35), kw=rr.uniform(0.5, 1.2), sw=rr.uniform(0.5, 1.2),
                     jit=Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-0.6, 1.0))) * 0.55,
                     spin=Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-1, 1))),
                     ph=[rr.uniform(0, 6.28) for _ in range(3)], fr=[rr.uniform(0.04, 0.11) for _ in range(3)]))
run = spring(None)
push = []
for i in range(N_SEG):
    R = ROCK[i]; imp = {}
    for f, val in kicks.items(): imp[f + R['delay']] = imp.get(f + R['delay'], 0.0) + IMP_KICK * val * R['kw']
    for f, val in snares.items(): imp[f + R['delay']] = imp.get(f + R['delay'], 0.0) + IMP_SNARE * val * R['sw']
    arr = [min(1.6, max(-0.2, R['amp'] * x / P0)) for x in run(imp)]; push.append(arr); chan['rk%02d' % i] = arr
chan['push_env'] = [min(1.0, sum(abs(push[i][f]) for i in range(N_SEG)) / N_SEG * 1.8) for f in range(NF + 2)]
for n in range(BUCKETS):
    d = n * BUCKET_DELAY
    chan['snare_d%d' % n] = [snare[max(1, f - d)] if f - d >= 1 else 0.0 for f in range(NF + 2)]
for k, arr in chan.items():
    ctrl[k] = 0.0
    for f in range(1, NF + 1):
        ctrl[k] = arr[f]; ctrl.keyframe_insert('["%s"]' % k, frame=f)
ctrl['source'] = SOURCE
P = add_obj('E6_Params', None, C_AUDIO)
for k, v in PARAMS.items(): P[k] = v
for k, v in THEME.items(): P['theme_' + k] = list(v)
json.dump({'bpm': BPM, 'fps': FPS, 'frames': NF, 'source': SOURCE, 'kicks': kicks, 'snares': snares},
          open(os.path.join(os.path.dirname(OUT), 'e6_gatilhos_%s.json' % SOURCE), 'w'), indent=1)
PV = lambda *names: {n: (P, '["%s"]' % n) for n in names}

# ---------------------------------------------------------------- nucleo (esfera)
me = bpy.data.meshes.new('Core_Sphere'); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=SPHERE_R)
for f in bm.faces: f.smooth = True
bm.to_mesh(me); bm.free()
sphere = add_obj('Core_Sphere', me, C_CORE); sphere.location = (0, 0, SPHERE_Z); sphere.visible_shadow = False
ms = mat('Core_Mat', (0.004, 0.004, 0.005), 0.0, 0.25)
nt = ms.node_tree; bsdf = nt.nodes['Principled BSDF']
lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.25
pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.2
mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
nt.links.new(lw.outputs['Fresnel'], pw.inputs[0])
nt.links.new(pw.outputs[0], mx.inputs['A'])
mx.inputs['B'].default_value = (*THEME['hot'], 1)
nt.links.new(mx.outputs['Result'], bsdf.inputs['Emission Color'])
bsdf.inputs['Emission Strength'].default_value = 3.0
sphere.data.materials.append(ms)
add_driver(nt, 'nodes["Principled BSDF"].inputs["Emission Strength"].default_value', None,
           'rim_base+rim_gain*(0.5*b+0.5*k)', dict(PV('rim_base', 'rim_gain'), b=(ctrl, '["bass_s"]'), k=(ctrl, '["kick"]')))
for a in range(3):  # scale_punch
    add_driver(sphere, 'scale', a, '1+sphere_punch*(0.5*b+0.5*k)', dict(PV('sphere_punch'), b=(ctrl, '["bass_s"]'), k=(ctrl, '["kick"]')))
ph = [0.0, 1.3, 2.6]
for a, (fr, amp) in enumerate(((2.7, 1.0), (3.1, 0.5), (3.7, 1.0))):  # shake
    base = f5(SPHERE_Z) + '+' if a == 2 else ''
    add_driver(sphere, 'location', a, base + 'sh*k*%.2f*sin(frame*%.2f+%.2f)' % (amp, fr, ph[a]), dict(PV('shake_amp'), k=(ctrl, '["kick"]'), sh=(P, '["shake_amp"]')))

# luz quente saindo do nucleo (ilumina o solo) + luz fria de preenchimento
ld = bpy.data.lights.new('Hot_Light', 'POINT'); ld.color = THEME['hot']; ld.shadow_soft_size = 0.35; ld.energy = PARAMS['light_base']
hot = add_obj('Hot_Light', ld, C_CORE); hot.location = (0, 0, SPHERE_Z)
add_driver(ld, 'energy', None, 'light_base+light_gain*(0.5*b+0.5*k)', dict(PV('light_base', 'light_gain'), b=(ctrl, '["bass_s"]'), k=(ctrl, '["kick"]')))
fd = bpy.data.lights.new('Cold_Fill', 'AREA'); fd.color = THEME['ambient']; fd.energy = 250.0; fd.size = 6.0
fill = add_obj('Cold_Fill', fd, C_ENV); fill.location = (-4.0, -3.5, 6.5)
tc = fill.constraints.new('TRACK_TO'); tc.target = sphere; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'

# ---------------------------------------------------------------- anel segmentado: rochas de asteroide (4 variantes-base, instancias) + veios de energia
from mathutils import noise as mnoise
def rock_mesh(name, seed, dims=(0.40, 0.66, 0.28)):
    """Cubo subdividido, deslocado por ruido (cristas + dentes), com lascas: pedra facetada, nada liso."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co.x *= dims[0]; v.co.y *= dims[1]; v.co.z *= dims[2]
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=6, use_grid_fill=True)
    rr = random.Random(seed); off = Vector((rr.uniform(0, 50), rr.uniform(0, 50), rr.uniform(0, 50)))
    chips = [Vector((rr.uniform(-1, 1) * dims[0], rr.uniform(-1, 1) * dims[1], rr.uniform(-1, 1) * dims[2])) for _ in range(4)]
    for v in bm.verts:
        p = v.co.copy(); d = p.normalized()
        h = 0.060 * mnoise.noise(p * 3.0 + off) + 0.022 * mnoise.noise(p * 9.0 + off * 2) + 0.010 * abs(mnoise.noise(p * 22.0 + off * 3))
        for c in chips:                                  # lascas: afunda perto de pontos aleatorios
            dist = (p - c).length
            if dist < 0.16: h -= (0.16 - dist) * 0.45
        v.co += d * h
    bm.normal_update()
    for f in bm.faces: f.smooth = False                  # facetado (pedra dura)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return me

def rock_energy_mat():
    """Asteroide + energia: rocha procedural escura e rugosa; veios de energia (borda de voronoi) na cor 'hot', com brilho pelo empurrao."""
    m = bpy.data.materials.new('Seg_Rock_Energy'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']; b.inputs['Metallic'].default_value = 0.12; b.inputs['Roughness'].default_value = 0.88
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (5.0, 5.0, 5.0)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.2; nz.inputs['Detail'].default_value = 14.0; nz.inputs['Roughness'].default_value = 0.65
    L.new(mp.outputs['Vector'], nz.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (0.020, 0.018, 0.017, 1); ramp.color_ramp.elements[1].color = (0.30, 0.255, 0.215, 1)
    ramp.color_ramp.elements[0].position = 0.30; ramp.color_ramp.elements[1].position = 0.75
    L.new(nz.outputs['Fac'], ramp.inputs['Fac']); L.new(ramp.outputs['Color'], b.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.6; bp.inputs['Distance'].default_value = 0.05
    L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    rr = N.new('ShaderNodeTexNoise'); rr.inputs['Scale'].default_value = 1.1; rr.inputs['Detail'].default_value = 2.0   # perturba o voronoi (veios tortos)
    L.new(mp.outputs['Vector'], rr.inputs['Vector'])
    vp = N.new('ShaderNodeVectorMath'); vp.operation = 'ADD'; L.new(mp.outputs['Vector'], vp.inputs[0]); L.new(rr.outputs['Color'], vp.inputs[1])
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs["Scale"].default_value = 0.55
    L.new(vp.outputs['Vector'], vo.inputs['Vector'])
    vr = N.new('ShaderNodeValToRGB'); e0, e1 = vr.color_ramp.elements[0], vr.color_ramp.elements[1]
    e0.position, e0.color = 0.0, (1, 1, 1, 1); e1.position, e1.color = 0.04, (0, 0, 0, 1)      # veio fino onde a distancia a borda ~ 0
    L.new(vo.outputs['Distance'], vr.inputs['Fac'])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
    L.new(vr.outputs['Color'], mx.inputs['A']); mx.inputs['B'].default_value = (*THEME['hot'], 1)
    L.new(mx.outputs['Result'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = PARAMS['energy_base']
    add_driver(nt, 'nodes["Principled BSDF"].inputs["Emission Strength"].default_value', None, 'energy_base+energy_gain*env',
               dict(PV('energy_base', 'energy_gain'), env=(ctrl, '["push_env"]')))
    return m

rock_mat = rock_energy_mat()
rock_variants = [rock_mesh('Seg_Rock_%d' % q, 11 + q * 7) for q in range(4)]
for rm in rock_variants: rm.materials.append(rock_mat)
tilt = Euler((math.radians(RING_TILT_DEG), 0, 0)).to_matrix()
center = Vector((0, 0, SPHERE_Z)); cam_dir = (Vector(CAM_LOC) - center).normalized()
axis_n = tilt @ Vector((0, 0, 1)); rnd = random.Random(7)
for i in range(N_SEG):
    th = 2 * math.pi * i / N_SEG
    rad = tilt @ Vector((math.cos(th), math.sin(th), 0)); tan = tilt @ Vector((-math.sin(th), math.cos(th), 0))
    base = center + rad * RING_R
    rot = Matrix(((rad.x, tan.x, axis_n.x), (rad.y, tan.y, axis_n.y), (rad.z, tan.z, axis_n.z))).to_euler('XYZ')
    ob = add_obj('Seg_%02d' % i, rock_variants[i % 4], C_RING); ob.location = base; ob.rotation_euler = rot
    R = ROCK[i]; dirv = (rad + R['jit']).normalized()      # direcao PROPRIA: do centro para fora + desvio 3D
    vm = dict(PV('push_radial', 'tumble', 'push_scale', 'riff_lift', 'riff_scale', 'drift_amp'),
              p=(ctrl, '["rk%02d"]' % i), rf=(ctrl, '["riff_pc%d"]' % (i * 12 // N_SEG)))
    for a in range(3):
        drift = 'drift_amp*sin(frame*%.3f+%.2f)' % (R['fr'][a], R['ph'][a])
        add_driver(ob, 'location', a, '%s+%s*push_radial*p+%s*riff_lift*rf+%s' % (f5(base[a]), f5(dirv[a]), f5(axis_n[a]), drift), vm)
        add_driver(ob, 'rotation_euler', a, '%s+tumble*p*%s+0.15*sin(frame*%.3f+%.2f)' % (f5(rot[a]), f5(R['spin'][a]), R['fr'][a] * 0.8, R['ph'][(a + 1) % 3]), vm)
        add_driver(ob, 'scale', a, '1+push_scale*abs(p)+riff_scale*rf', vm)

# ---------------------------------------------------------------- solo + escombros (so para a luz ter onde cair; tema trocavel)
gm = bpy.data.meshes.new('Ground'); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=120, y_segments=120, size=34.0)
rg = random.Random(3)
for v in bm.verts: v.co.z = (math.sin(v.co.x * 0.9) * math.cos(v.co.y * 0.7) * 0.30) + (math.sin(v.co.x * 2.3 + v.co.y * 1.7) * 0.10) + rg.uniform(-0.04, 0.04)
for f in bm.faces: f.smooth = True
bm.to_mesh(gm); bm.free()
ground = add_obj('Ground', gm, C_ENV)
mg = mat('Ground_Mat', THEME['ground'], 0.0, 0.72); ground.data.materials.append(mg)
nt = mg.node_tree; nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 12.0
bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 2.2; bp.inputs['Distance'].default_value = 0.6
tcn = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tcn.outputs['Object'], nz.inputs['Vector'])   # coordenada de objeto: sem esticar
nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], nt.nodes['Principled BSDF'].inputs['Normal'])
rocks = []
for q in range(4):
    rm = bpy.data.meshes.new('Rock_%d' % q); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    rr = random.Random(20 + q)
    for v in bm.verts: v.co *= rr.uniform(0.65, 1.2)
    bm.to_mesh(rm); bm.free(); rm.materials.append(mg); rocks.append(rm)
q = 0
while q < 48:
    ang = rg.uniform(0, 2 * math.pi); dist = rg.uniform(5.0, 16)
    px, py = math.cos(ang) * dist, math.sin(ang) * dist
    if py < -1.5 and abs(px) < 4.5: continue          # fora do cone da camera (primeiro plano limpo)
    ob = add_obj('Rock_%02d' % q, rocks[q % 4], C_ENV); s = rg.uniform(0.15, 0.6); q += 1
    ob.location = (math.cos(ang) * dist, math.sin(ang) * dist, s * 0.35); ob.scale = (s, s * rg.uniform(0.7, 1.3), s * rg.uniform(0.6, 1.0)); ob.rotation_euler = (rg.uniform(0, 3), rg.uniform(0, 3), rg.uniform(0, 3))

# ---------------------------------------------------------------- mundo e camera (9:16)
w = bpy.data.worlds.new('W'); w.use_nodes = True; sc.world = w
bgn = w.node_tree.nodes['Background']; bgn.inputs[0].default_value = (0.002, 0.012, 0.011, 1); bgn.inputs[1].default_value = 1.0
cd = bpy.data.cameras.new('Cam'); cd.lens = CAM_LENS; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0
cam = add_obj('Cam', cd, C_ENV); cam.location = CAM_LOC; sc.camera = cam
tgt = add_obj('Cam_Target', None, C_ENV); tgt.location = CAM_TARGET
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
try: sc.eevee.taa_render_samples = 48
except Exception: pass

def add_glow():
    """T-12 (parcial): glow no compositor. API do Blender 5.x (compositing_node_group); falha = segue sem glow."""
    try:
        ng = bpy.data.node_groups.new('E6_Comp', 'CompositorNodeTree')
        ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        rl = ng.nodes.new('CompositorNodeRLayers'); gl = ng.nodes.new('CompositorNodeGlare'); out = ng.nodes.new('NodeGroupOutput')
        for gt in ('Bloom', 'Fog Glow'):               # Blender 5.2: o tipo e um socket de menu ('Type'), padrao 'Streaks'
            try: gl.inputs['Type'].default_value = gt; break
            except Exception: pass
        for k, v in (('Threshold', 0.8), ('Strength', 0.7), ('Size', 0.6), ('Smoothness', 0.4)):
            try: gl.inputs[k].default_value = v
            except Exception as e: print('glare input', k, 'falhou', e)
        print('glare Type =', gl.inputs['Type'].default_value)
        ng.links.new(rl.outputs['Image'], gl.inputs['Image']); ng.links.new(gl.outputs['Image'], out.inputs[0])
        sc.compositing_node_group = ng
        return 'glow OK'
    except Exception as e:
        return 'glow FALHOU: %r' % e
print(add_glow())


# ---------------------------------------------------------------- audio da cena (fonte 'sweet'): trecho do WAV salvo no .blend (tocar no Blender)
SWEET_WAV = 'C:/Projetos/SpaceAndTime/reference/SWEET DISPOSITION [AUDIO TEST].wav'   # somente leitura (Space & Time); o trecho usado e COPIADO para assets/audio
def add_scene_audio():
    import wave
    out = 'F:/Projetos_2/Visualizer_2027/assets/audio/sweet_clip_%ds_%df.wav' % (int(CLIP_START), NF)
    w = wave.open(SWEET_WAV, 'rb'); sr = w.getframerate()
    w.setpos(int(CLIP_START * sr)); data = w.readframes(int(NF / FPS * sr))
    o = wave.open(out, 'wb'); o.setnchannels(w.getnchannels()); o.setsampwidth(w.getsampwidth()); o.setframerate(sr); o.writeframes(data); o.close(); w.close()
    se = sc.sequence_editor or sc.sequence_editor_create()
    (se.strips if hasattr(se, 'strips') else se.sequences).new_sound('Musica', out, 1, 1)
    sc.sync_mode = 'AUDIO_SYNC'; sc.use_audio_scrub = True
    return out
if SOURCE == 'sweet': print('audio da cena:', add_scene_audio())

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('E6 OK', OUT, 'fonte', SOURCE, 'kicks', sorted(kicks), 'snares', sorted(snares))
