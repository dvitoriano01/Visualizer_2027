# C1 / 03 — Camera do clipe: poses (e, depois, keyframes por audio) RELATIVAS a camera da foto. Lente * CROP para a
# borda da imagem nunca entrar no quadro. Movimentos validos: dolly, truck, pedestal, orbita pequena (limites medidos).
import bpy, math
from mathutils import Matrix, Vector
import c1_params as P


def pose_matrix(M0, off, yaw_deg):
    M = M0 @ Matrix.Translation(Vector(off))
    if yaw_deg:
        piv = M0 @ Vector((0, 0, -P.PIVOT))
        M = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(yaw_deg), 4, 'Z') @ Matrix.Translation(-piv) @ M
    return M


def make_pose_cameras(sc, src):
    cams = []
    for name, off, yaw in P.POSES:
        cd = src.data.copy(); cd.name = 'C1_cam_' + name; cd.lens = src.data.lens * P.CROP
        c = bpy.data.objects.new('C1_cam_' + name, cd); sc.collection.objects.link(c)
        c.matrix_world = pose_matrix(src.matrix_world.copy(), off, yaw); cams.append((name, c))
    return cams
