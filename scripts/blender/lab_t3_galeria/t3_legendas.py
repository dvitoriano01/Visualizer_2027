# Legendas do C5 (cabecalho, rodape, globo no 9:16) na galeria 3D, paradas na tela em qualquer camera.
# As legendas sao montadas num suporte (vazio) como se ele fosse a camera; o suporte segue a camera do plano.
import bpy
from mathutils import Matrix

LEG = dict(principal_m=2.0, close_frac=0.92, lente_base=32.0)   # profundidade; lente para a qual o layout foi desenhado


def constroi(sc, P5, c5_texto, planos, cor=(1.0, 0.35, 0.45)):
    P5.RENDER['res'] = (sc.render.resolution_x, sc.render.resolution_y)
    cam0 = sc.camera
    nomes = {m.name.split('_', 1)[1]: m.camera for m in sc.timeline_markers}
    nomes.setdefault('principal', cam0)
    hud = bpy.data.objects.new('T3_HUD', None)
    sc.collection.objects.link(hud)
    hud.rotation_mode = 'QUATERNION'
    c5_texto.constroi(sc, P5, hud)
    c5_texto.anima_hud(sc, P5, hud, cor)
    c5_texto.formato(sc, P5, hud)
    for o in hud.children_recursive:
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    for m in bpy.data.materials:
        if m.name.startswith('C5_M_') and ('Base' in m.name or 'Sombra' in m.name):
            m.surface_render_method = 'BLENDED'                 # degrade liso no EEVEE
    anterior, cortes = None, set()
    for a, b, tipo in planos:
        cam = nomes.get(tipo, cam0)
        cortes.add(a - 1)
        for f in range(a, b + 1):
            sc.frame_set(f)
            bpy.context.view_layer.update()
            d = LEG['principal_m'] if tipo == 'principal' else LEG['close_frac'] * cam.data.dof.focus_distance
            lente = cam.data.lens
            k = LEG['lente_base'] / lente
            sobe = cam.data.shift_y * cam.data.sensor_width / lente * d
            M = cam.matrix_world @ Matrix.Translation((0, sobe, 0)) @ Matrix.Diagonal((k * d, k * d, d, 1.0))
            hud.location, hud.rotation_quaternion, hud.scale = M.decompose()
            if anterior:
                hud.rotation_quaternion.make_compatible(anterior)
            anterior = hud.rotation_quaternion.copy()
            for canal in ('location', 'rotation_quaternion', 'scale'):
                hud.keyframe_insert(canal, frame=f)
    import c5_cameras
    c5_cameras._constante(hud, cortes)
    sc.frame_set(1)
    print('T3 legendas: %d objetos' % len(hud.children_recursive), flush=True)
