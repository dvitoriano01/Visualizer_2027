# Grade de cor do render_spec v0.2: LUT 3D .cube (ou paleta de gradiente -> .cube 33^3) aplicado pelo OCIO do Blender (caminho A medido em
# docs/sessions/2026-12-12_LUT_BLENDER.md): config OCIO gerada por job (cache por sha1), com views "<view> + grade" que aplicam o LUT DEPOIS do view transform.
# Caminhos RELATIVOS na config (o OCIO separa search_path por ':' e quebra "C:\..."): luts/filmic/icc do Blender ficam em <cache>/_base/ e a config em <cache>/<sha1>/.
import os, re, json, hashlib, shutil, math
import numpy as np

SUFIXO_VIEW = ' + grade'
NOME_COLORSPACE = 'sRGB + LUT grade'
CUBE_MAX_N = 65
CUBE_MAX_BYTES = 8 * 1024 * 1024
LUMA = np.array([0.2126, 0.7152, 0.0722])


class GradeErro(Exception):
    """codigo: 'spec' (saida 2) ou 'midia' (saida 3)."""
    def __init__(self, msg, codigo='spec'):
        super().__init__(msg); self.msg, self.codigo = msg, codigo


def valida_forma(g):
    """So a forma do campo `grade` (sem tocar em disco). Levanta GradeErro('spec')."""
    if g is None:
        return
    if not isinstance(g, dict):
        raise GradeErro('grade deve ser objeto ou null')
    for k in g:
        if k not in ('lut', 'paleta', 'escopo'):
            raise GradeErro('grade: campo desconhecido "%s"' % k)
    if ('lut' in g) == ('paleta' in g):
        raise GradeErro('grade: exatamente um entre lut e paleta')
    if g.get('escopo', 'tudo') != 'tudo':
        raise GradeErro('grade.escopo: so "tudo" no beta')
    if 'lut' in g:
        l = g['lut']
        if not isinstance(l, dict):
            raise GradeErro('grade.lut deve ser objeto')
        for k in l:
            if k not in ('arquivo', 'forca'):
                raise GradeErro('grade.lut: campo desconhecido "%s"' % k)
        a = l.get('arquivo')
        if not (isinstance(a, str) and os.path.isabs(a) and a.lower().endswith('.cube')):
            raise GradeErro('grade.lut.arquivo deve ser caminho ABSOLUTO de um .cube')
        f = l.get('forca', 1)
        if not (isinstance(f, (int, float)) and not isinstance(f, bool) and 0 <= f <= 1):
            raise GradeErro('grade.lut.forca fora de 0..1')
    else:
        p = g['paleta']
        if not isinstance(p, dict) or set(p) - {'paradas'}:
            raise GradeErro('grade.paleta deve ser {paradas}')
        ps = p.get('paradas')
        if not (isinstance(ps, list) and 2 <= len(ps) <= 8):
            raise GradeErro('grade.paleta.paradas deve ter 2 a 8 itens')
        for it in ps:
            if not (isinstance(it, dict) and set(it) == {'pos', 'cor'} and isinstance(it['pos'], (int, float)) and not isinstance(it['pos'], bool) and 0 <= it['pos'] <= 1
                    and isinstance(it['cor'], str) and re.fullmatch(r'#[0-9a-fA-F]{6}', it['cor'])):
                raise GradeErro('grade.paleta.paradas[]: {pos 0..1, cor "#rrggbb"}')


def le_cube(caminho):
    """Valida e le um .cube 3D. Levanta GradeErro('spec') para conteudo invalido e GradeErro('midia') se o arquivo nao existe/nao le."""
    if not os.path.isfile(caminho):
        raise GradeErro('LUT nao encontrado: %s' % caminho, 'midia')
    if os.path.getsize(caminho) > CUBE_MAX_BYTES:
        raise GradeErro('LUT maior que %d MB' % (CUBE_MAX_BYTES // 1048576))
    n, vals = 0, []
    try:
        for ln in open(caminho, encoding='utf-8', errors='strict'):
            p = ln.split()
            if not p or p[0].startswith('#'):
                continue
            k = p[0]
            if k == 'TITLE':
                continue
            if k == 'LUT_1D_SIZE':
                raise GradeErro('LUT 1D nao suportado (so LUT_3D_SIZE)')
            if k == 'LUT_3D_SIZE':
                n = int(p[1]); continue
            if k in ('DOMAIN_MIN', 'DOMAIN_MAX'):
                if [float(x) for x in p[1:4]] != ([0.0] * 3 if k == 'DOMAIN_MIN' else [1.0] * 3):
                    raise GradeErro('LUT com DOMAIN fora de 0..1')
                continue
            if len(p) != 3:
                raise GradeErro('LUT: linha de dados deve ter 3 valores')
            vals.append((float(p[0]), float(p[1]), float(p[2])))
    except UnicodeDecodeError:
        raise GradeErro('LUT nao e texto UTF-8')
    except ValueError:
        raise GradeErro('LUT com numero invalido')
    if not (2 <= n <= CUBE_MAX_N):
        raise GradeErro('LUT_3D_SIZE ausente ou fora de 2..%d' % CUBE_MAX_N)
    if len(vals) != n ** 3:
        raise GradeErro('LUT: esperadas %d linhas de dados, achei %d' % (n ** 3, len(vals)))
    a = np.array(vals, np.float64)
    if not np.isfinite(a).all():
        raise GradeErro('LUT com valores nao finitos')
    return np.clip(a, 0, 1).reshape(n, n, n, 3)       # [b][g][r]


def paleta_para_cube(paradas, n=33):
    """Mapa de gradiente por luminancia (pesos Rec.709 sobre o RGB CODIFICADO), interpolacao linear no sRGB codificado, extremos seguram a cor."""
    ps = sorted([(float(p['pos']), [int(p['cor'][i:i + 2], 16) / 255.0 for i in (1, 3, 5)]) for p in paradas], key=lambda x: x[0])
    pos = np.array([p[0] for p in ps]); cores = np.array([p[1] for p in ps])
    t = np.linspace(0, 1, n)
    B, G, R = np.meshgrid(t, t, t, indexing='ij')
    L = np.clip(np.stack([R, G, B], -1) @ LUMA, 0, 1)
    out = np.stack([np.interp(L, pos, cores[:, c]) for c in range(3)], -1)
    return out


def mistura_identidade(lut, forca):
    n = lut.shape[0]
    t = np.linspace(0, 1, n)
    B, G, R = np.meshgrid(t, t, t, indexing='ij')
    ident = np.stack([R, G, B], -1)
    return ident + float(forca) * (lut - ident)


def grava_cube(caminho, lut):
    n = lut.shape[0]
    with open(caminho, 'w', newline='\n') as fh:
        fh.write('LUT_3D_SIZE %d\nDOMAIN_MIN 0.0 0.0 0.0\nDOMAIN_MAX 1.0 1.0 1.0\n' % n)
        fh.write('\n'.join('%.6f %.6f %.6f' % tuple(v) for v in lut.reshape(-1, 3)) + '\n')


def pasta_cache():
    return os.environ.get('ZENTRAW_OCIO_CACHE') or os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'lab', 'ocio_cache'))


def _config_texto(blender_cm):
    txt = open(blender_cm + '/config.ocio', encoding='utf-8').read()
    assert txt.count('search_path: "icc:luts:filmic"') == 1
    txt = txt.replace('search_path: "icc:luts:filmic"', 'search_path: "../_base/icc:../_base/luts:../_base/filmic:lut"')
    # views do display sRGB baseadas em view_transform (as de "colorspace:", ex.: Raw/Filmic Log, ficam sem grade)
    bloco = txt.split('displays:\n  sRGB:\n', 1)[1].split('\n  Display P3:', 1)[0]
    vs = re.findall(r'- !<View> \{name: (.+?), view_transform: (.+?), display_colorspace: sRGB\}', bloco)
    views = ''.join('    - !<View> {name: %s%s, view_transform: %s, display_colorspace: %s}\n' % (n, SUFIXO_VIEW, vt, NOME_COLORSPACE) for n, vt in vs)
    cs = ('  - !<ColorSpace>\n    name: %s\n    family: Display\n    equalitygroup:\n    bitdepth: 32f\n    description: |\n      sRGB display + LUT 3D (.cube) depois do view transform\n    isdata: false\n'
          '    from_display_reference: !<GroupTransform>\n      children:\n'
          '        - !<ColorSpaceTransform> {src: cie_xyz_d65_interchange, dst: Linear Rec.709}\n'
          '        - !<ExponentWithLinearTransform> {gamma: 2.4, offset: 0.055, direction: inverse}\n'
          '        - !<FileTransform> {src: grade.cube, interpolation: tetrahedral}\n\n') % NOME_COLORSPACE
    txt = txt.replace('  Display P3:\n    - !<View> {name: Standard', views + '  Display P3:\n    - !<View> {name: Standard', 1)
    txt = txt.replace('active_views: [', 'active_views: [' + ', '.join(n + SUFIXO_VIEW for n, _ in vs) + ', ', 1)
    txt = txt.replace('display_colorspaces:\n', 'display_colorspaces:\n' + cs, 1)
    return txt, [n for n, _ in vs]


def preparar(grade, blender_cm):
    """grade ja com a forma valida. Gera (ou reaproveita do cache) a config OCIO. Retorna dict(config, sha1, tipo, forca, cache_hit, views)."""
    if 'lut' in grade:
        lut = le_cube(grade['lut']['arquivo']); forca = float(grade['lut'].get('forca', 1)); tipo = 'lut'
        if forca < 1:
            lut = mistura_identidade(lut, forca)
    else:
        lut = paleta_para_cube(grade['paleta']['paradas']); forca = 1.0; tipo = 'paleta'
    h = hashlib.sha1(np.round(lut, 6).tobytes() + b'|grade_ocio.v1').hexdigest()
    raiz = pasta_cache(); pasta = '%s/%s' % (raiz.replace('\\', '/'), h[:20]); config = pasta + '/config.ocio'
    hit = os.path.isfile(config) and os.path.isfile(pasta + '/lut/grade.cube')
    if not hit:
        base = raiz + '/_base'
        for d in ('icc', 'luts', 'filmic'):
            if not os.path.isdir(base + '/' + d):
                shutil.copytree(blender_cm + '/' + d, base + '/' + d)
        os.makedirs(pasta + '/lut', exist_ok=True)
        grava_cube(pasta + '/lut/grade.cube', lut)
        txt, _ = _config_texto(blender_cm)
        open(config, 'w', encoding='utf-8', newline='\n').write(txt)
    return dict(config=config, sha1=h, tipo=tipo, forca=forca, cache_hit=hit, cube_n=int(lut.shape[0]))
