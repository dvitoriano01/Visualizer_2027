# C5 / fontes — as luzes que EXISTEM na foto (plano de lab_c4_luz_zonas/c4_analise.py) viram luzes 3D que reagem ao audio.
# Cada fonte do plano e achada na malha da Foto3D por raio a partir da camera da foto: nada de posicao fixa na tela.
import bpy, os, json, subprocess
from mathutils import Vector

CANAIS = (('kick', 'kick'), ('caixa', 'snare'), ('hat', 'hat'))   # (canal do plano, sinal de audio)


def plano_de(P):
    """Le o plano da foto; se nao existir, roda a analise (qualquer foto do usuario)."""
    caminho = P.LAB + '/%s_plano.json' % os.path.splitext(os.path.basename(P.FOTO))[0]
    if not os.path.exists(caminho):
        subprocess.run([bpy.app.binary_path, '-b', '--factory-startup', '--python',
                        P.ROOT + '/scripts/blender/lab_c4_luz_zonas/c4_analise.py', '--', P.FOTO], check=True)
    with open(caminho, encoding='utf-8') as fh:
        return json.load(fh)


def constroi(sc, P, fotos, info):
    """-> lista de dicts(obj, sinal, forca). Chamar DEPOIS da foto 3D e ANTES do seguidor."""
    F = P.FONTES
    plano = plano_de(P)
    img = bpy.data.images.load(P.FOTO, check_existing=True)
    w, h = img.size
    W, H = plano['tamanho']                      # o plano foi feito sobre o recorte central 9:16, qualquer que seja o render
    s = max(W / w, H / h); gw, gh = w * s, h * s
    sensor, lente = sc.camera.data.sensor_width, info['lente_foto']
    dg = bpy.context.evaluated_depsgraph_get()
    luzes, perdidas = [], 0
    for canal, sinal in CANAIS:
        lista = plano['canais'].get(canal) or []
        if isinstance(lista, dict):
            lista = lista.get('fontes', [])
        for i, f in enumerate(lista[:F['max_por_canal']]):
            u = (f['fx'] * W + (gw - W) / 2) / gw
            v = (f['fy'] * H + (gh - H) / 2) / gh            # v = 0 em cima
            d = Vector(((u - 0.5) * sensor / lente, (0.5 - v) * sensor * (h / w) / lente, -1.0)).normalized()
            ponto = None
            for ob in (fotos[1], fotos[0]):                  # frente; se o raio passar num rasgo, o fundo
                ok, p, _, _ = ob.evaluated_get(dg).ray_cast(Vector((0, 0, 0)), d)
                if ok:
                    ponto = p; break
            if ponto is None:
                perdidas += 1; continue
            ld = bpy.data.lights.new('C5_Fonte_%s_%d' % (canal, i), 'POINT')
            ld.color = f.get('cor', (1.0, 0.9, 0.8))[:3]; ld.shadow_soft_size = F['raio']; ld.energy = F['base']
            lo = bpy.data.objects.new(ld.name, ld); sc.collection.objects.link(lo)
            lo.matrix_world = fotos[1].matrix_world.copy()
            lo.location = fotos[1].matrix_world @ (ponto - d * F['afasta'])
            lo.rotation_euler = (0, 0, 0)
            # potencia cresce com a distancia: o halo de uma lampada ao fundo continua visivel no quadro
            escala = min(F['dist_max'], max(0.5, (ponto.length / F['dist_ref']))) ** 1.0
            lo['forca'] = escala
            luzes.append(dict(obj=lo, sinal=sinal, forca=escala))
    print('C5 fontes da foto:', len(luzes), 'luzes (%d sem superficie) | cena %s' % (perdidas, plano['tipo_cena']['tipo']), flush=True)
    return luzes


def anima(P, luzes, ch, nf, mult=1.0):
    F = P.FONTES
    for L in luzes:
        ld = L['obj'].data
        for i in range(nf):
            ld.energy = mult * (F['base'] + F['pico'] * L['forca'] * float(ch[L['sinal']][i]))
            ld.keyframe_insert('energy', frame=i + 1)
