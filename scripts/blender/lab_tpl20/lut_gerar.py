# Gera os LUTs .cube de teste (33^3) e uma config OCIO derivada da do Blender 5.2 (a original NAO e alterada) para medir o caminho "LUT no Blender".
#   blender -b --factory-startup --python lut_gerar.py
# Saidas: assets/lut/teal_orange_33.cube, assets/lut/tres_cores_33.cube, lab/ocio_lut/config.ocio (aponta por caminho absoluto para luts/filmic/icc do Blender).
# Convencao do .cube: entrada/saida em RGB 0-1 CODIFICADO em sRGB (LUT de look para video Rec.709), canal R varia mais rapido.
import os, sys, json
import numpy as np

RAIZ = 'F:/Projetos_2/Visualizer_2027'
LUT_DIR = RAIZ + '/assets/lut'
OCIO_DIR = RAIZ + '/lab/ocio_lut'
BLENDER_CM = 'C:/Program Files/Blender Foundation/Blender 5.2/5.2/datafiles/colormanagement'
N = 33
LUMA = np.array([0.2126, 0.7152, 0.0722])


def _suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def teal_orange(rgb):
    """Teal nas sombras, laranja nas altas luzes (tom dividido), preserva a luminancia, contraste suave. Retorna (rgb sem clamp)."""
    L = (rgb * LUMA).sum(-1, keepdims=True)
    sh = np.array([0.05, 0.42, 0.52]); hi = np.array([1.00, 0.60, 0.28])
    alvo = sh + (hi - sh) * _suave(0.15, 0.85, L)
    alvo = alvo * (L / np.maximum((alvo * LUMA).sum(-1, keepdims=True), 1e-4))
    out = rgb + 0.55 * (alvo - rgb)                       # mistura 55% com o alvo
    out = out + 0.10 * (_suave(0.0, 1.0, out) - out)      # curva S leve
    return out


def tres_cores(rgb):
    """Mapa de gradiente por luminancia com SO 3 cores: azul-noite (0) -> magenta (0,5) -> creme (1), interpolacao linear no espaco codificado."""
    L = np.clip((rgb * LUMA).sum(-1, keepdims=True), 0, 1)
    c0 = np.array([0.03, 0.02, 0.12]); c1 = np.array([0.85, 0.15, 0.45]); c2 = np.array([1.00, 0.93, 0.75])
    return np.where(L < 0.5, c0 + (c1 - c0) * (L / 0.5), c1 + (c2 - c1) * ((L - 0.5) / 0.5))


def grade_cube(f, n=N):
    """Retorna (lut[b,g,r,3] ja com clamp 0-1, fracao de nos que precisaram de clamp antes de gravar)."""
    t = np.linspace(0, 1, n)
    B, G, R = np.meshgrid(t, t, t, indexing='ij')
    rgb = np.stack([R, G, B], -1)
    bruto = f(rgb)
    pre = float(((bruto < -1e-6) | (bruto > 1 + 1e-6)).any(-1).mean())
    return np.clip(bruto, 0, 1), pre


def grava_cube(caminho, lut, titulo):
    n = lut.shape[0]
    with open(caminho, 'w', newline='\n') as fh:
        fh.write('TITLE "%s"\nLUT_3D_SIZE %d\nDOMAIN_MIN 0.0 0.0 0.0\nDOMAIN_MAX 1.0 1.0 1.0\n' % (titulo, n))
        for b in range(n):
            for g in range(n):
                for r in range(n):
                    fh.write('%.6f %.6f %.6f\n' % tuple(lut[b, g, r]))


def le_cube(caminho):
    n = 0; vals = []
    for ln in open(caminho):
        p = ln.split()
        if not p or p[0] in ('TITLE', 'DOMAIN_MIN', 'DOMAIN_MAX'):
            continue
        if p[0] == 'LUT_3D_SIZE':
            n = int(p[1]); continue
        vals.append([float(x) for x in p[:3]])
    return np.array(vals, np.float32).reshape(n, n, n, 3)


# ---- config OCIO: nomes de LUT -> arquivo
LUTS = {'TealOrange': 'teal_orange_33.cube', 'TresCores': 'tres_cores_33.cube'}
VIEWS_BASE = [('Standard', 'Standard'), ('Khronos PBR Neutral', 'Khronos PBR Neutral sRGB')]   # (nome da view, view_transform)


def gera_config():
    txt = open(BLENDER_CM + '/config.ocio', encoding='utf-8').read()
    base = BLENDER_CM
    # O OCIO separa search_path por ':' (quebra "C:\\..."), entao copiamos luts/filmic/icc do Blender para a pasta da config e usamos caminhos RELATIVOS
    txt = txt.replace('search_path: "icc:luts:filmic"', 'search_path: "icc:luts:filmic:lut"')
    srgb_disp = ('        - !<ColorSpaceTransform> {src: cie_xyz_d65_interchange, dst: Linear Rec.709}\n'
                 '        - !<ExponentWithLinearTransform> {gamma: 2.4, offset: 0.055, direction: inverse}\n')
    disp_cs, views, looks, cspaces = '', '', '', ''
    for nome, arq in LUTS.items():
        disp_cs += ('  - !<ColorSpace>\n    name: sRGB + LUT %s\n    family: Display\n    equalitygroup:\n    bitdepth: 32f\n    description: |\n'
                    '      sRGB display + LUT 3D .cube aplicado DEPOIS do view transform (espaco codificado)\n    isdata: false\n'
                    '    from_display_reference: !<GroupTransform>\n      children:\n%s        - !<FileTransform> {src: %s, interpolation: tetrahedral}\n\n') % (nome, srgb_disp, arq)
        for vn, vt in VIEWS_BASE:
            views += '    - !<View> {name: %s + %s, view_transform: %s, display_colorspace: sRGB + LUT %s}\n' % (vn, nome, vt, nome)
        looks += ('  - !<Look>\n    name: LUT %s\n    process_space: sRGB Encoded Rec.709\n    description: LUT 3D .cube como Look (aplicado ANTES do view transform, em sRGB codificado)\n'
                  '    transform: !<FileTransform> {src: %s, interpolation: tetrahedral}\n\n') % (nome, arq)
        cspaces += ('  - !<ColorSpace>\n    name: Grade %s\n    family: Utility\n    equalitygroup:\n    bitdepth: 32f\n    description: |\n'
                    '      Linear Rec.709 -> sRGB codificado -> LUT -> linear (para o no Convert Colorspace do compositor)\n    isdata: false\n'
                    '    from_scene_reference: !<GroupTransform>\n      children:\n'
                    '        - !<ColorSpaceTransform> {src: ACES2065-1, dst: Linear Rec.709}\n'
                    '        - !<ExponentWithLinearTransform> {gamma: 2.4, offset: 0.055, direction: inverse}\n'
                    '        - !<FileTransform> {src: %s, interpolation: tetrahedral}\n'
                    '        - !<ExponentWithLinearTransform> {gamma: 2.4, offset: 0.055}\n\n') % (nome, arq)   # valores NATIVOS do espaco = Linear Rec.709 graduado (nao reconverter para ACES)
    cspaces += ('  - !<ColorSpace>\n    name: sRGB Encoded Rec.709\n    family: Utility\n    equalitygroup:\n    bitdepth: 32f\n    description: |\n'
                '      Rec.709 codificado com a curva sRGB composta (espaco de processo dos Looks de LUT)\n    isdata: false\n'
                '    from_scene_reference: !<GroupTransform>\n      children:\n'
                '        - !<ColorSpaceTransform> {src: ACES2065-1, dst: Linear Rec.709}\n'
                '        - !<ExponentWithLinearTransform> {gamma: 2.4, offset: 0.055, direction: inverse}\n\n')
    def ins_antes(marca, novo, t):
        assert t.count(marca) == 1, marca
        return t.replace(marca, novo + marca)
    txt = ins_antes('inactive_colorspaces:', '', txt)
    # views: apos a view "Raw" do display sRGB (primeira ocorrencia) -> inserimos antes de "  Display P3:"
    txt = ins_antes('  Display P3:\n    - !<View> {name: Standard', views, txt)
    txt = txt.replace('active_views: [', 'active_views: [' + ', '.join('%s + %s' % (vn, n) for n in LUTS for vn, _ in VIEWS_BASE) + ', ', 1)
    txt = ins_antes('display_colorspaces:\n', '', txt)
    txt = txt.replace('display_colorspaces:\n', 'display_colorspaces:\n' + disp_cs, 1)
    txt = txt.replace('\ncolorspaces:\n', '\ncolorspaces:\n' + cspaces, 1)
    txt = txt.replace('\nlooks:\n', '\nlooks:\n' + looks, 1)
    import shutil
    os.makedirs(OCIO_DIR, exist_ok=True)
    for d in ('icc', 'luts', 'filmic'):
        if not os.path.isdir(OCIO_DIR + '/' + d):
            shutil.copytree(BLENDER_CM + '/' + d, OCIO_DIR + '/' + d)
    os.makedirs(OCIO_DIR + '/lut', exist_ok=True)
    for arq in LUTS.values():
        shutil.copy(LUT_DIR + '/' + arq, OCIO_DIR + '/lut/' + arq)
    open(OCIO_DIR + '/config.ocio', 'w', encoding='utf-8', newline='\n').write(txt)


def main():
    os.makedirs(LUT_DIR, exist_ok=True)
    info = {}
    for nome, f, arq, titulo in (('TealOrange', teal_orange, 'teal_orange_33.cube', 'Teal-Orange teste (tom dividido)'), ('TresCores', tres_cores, 'tres_cores_33.cube', 'Tres cores (azul-noite, magenta, creme)')):
        lut, pre = grade_cube(f)
        grava_cube(LUT_DIR + '/' + arq, lut, titulo)
        info[nome] = dict(arquivo=arq, tamanho=N, bytes=os.path.getsize(LUT_DIR + '/' + arq), nos_com_clamp=round(pre, 4))
    gera_config()
    json.dump(info, open(LUT_DIR + '/lut_info.json', 'w'), indent=1)
    print('LUT_GERAR_OK', json.dumps(info))


if __name__ == '__main__':
    main()
