# LACRE: a capa vem lacrada num plastico impresso; a musica o estica, fura e rasga, e no drop ele abre e mostra o artista em cor. EXPERIMENT no motor, 2026-12-23
# (Zentraw E114/E124/E125). Direcao do dono: "vamos fazer o lacre se rasgando e revelando a imagem/foto de fundo".
# AQUI SO FICA O QUE E DO LACRE: a folha que rasga e enrola, o adesivo, os pedacos que voam, a impressao, e onde cada camera olha. O resto e do motor
# (tpl_core, capa_lib, capa_cortes) e das pecas comuns das capas (capa_pecas).
# ORIGEM: filme aprovado (labs/artstudio-spike/scripts/ponte/lacre_filme.py, 21/12); o desenho do rasgo, o relevo e os materiais sao os mesmos.
#   A folha e UMA malha com 15 abas. As formas dela (esticar, rasgar, abrir) sao 101 ESTADOS num PC2, iguais em qualquer musica; quem escolhe o estado
#   e a musica, pelo canal `folha`. O empurrao de dentro, a onda do bumbo e o balanco das abas sao Geometry Nodes.
import math, os, random, struct
from concurrent.futures import ThreadPoolExecutor
import bpy
import numpy as np
import capa_cortes as CC, capa_pecas as E, tpl_core as K

# plantas de labs/artstudio-spike/src/capa/templates/lacre.ts, em lados menores: furo (x, y, raio), nome do artista, adesivo (x, y, raio), meio do titulo e
# `liso` = onde o plastico fica esticado para a leitura (x, y, meia largura, meia altura, potencia, quanto). E A UNICA coisa que o formato muda (dono, 23/12, E122)
PLANTAS = {'9x16': dict(furo=(0.5, 0.7, 0.25), nome=(0.89, 0.27), selo=(0.2, 0.36, 0.12), titulo=(0.5, 1.22), lente=1.0, liso=((0.5, 1.36, 0.46, 0.27, 8, 0.72), (0.70, 0.30, 0.25, 0.085, 6, 0.75))),
           '16x9': dict(furo=(8 / 9, 0.35, 0.2), nome=(1.658, 0.12), selo=(0.275, 0.25, 0.15), titulo=(8 / 9, 0.76), lente=0.7, liso=((8 / 9, 0.76, 0.82, 0.15, 8, 0.72), (1.41, 0.15, 0.25, 0.07, 6, 0.75)))}
CLOSE_FURO = ('furo', 'chega')                 # momento obrigatorio: o plastico fura de perto
N_ESTICA, N_RASGA, N_ABRE, ABRE_S = 8, 32, 60, 1.2     # estados de cada parte da historia; ABRE_S = segundos que o drop leva para abrir tudo
CHEIO = N_ESTICA + N_RASGA
CANAIS = ('kick', 'caixa', 'baixo', 'drop', 'secao', 'aceso', 'drop_t', 'golpe_t', 'bate_t', 'folha', 'rasgo', 'incha', 'vento', 'giro_vel', 'giro_imp',
          'a_t', 'a_f', 'a_x', 'a_z', 'b_t', 'b_f', 'b_x', 'b_z')      # a e b: as duas ondas do bumbo no plastico (ha quanto tempo, forca, de onde sai)
# a tabela do designer: que sinal move o que, com dose e teto. Tres elementos reagem: o plastico (bumbo), os reflexos (bumbo e caixa) e o fundo aceso (baixo)
DOSE = {
    'onda_a': {'sinal': 'a_f', 'familia': 'batida', 'dose': 0.085, 'teto': 0.14},
    'onda_b': {'sinal': 'b_f', 'familia': 'batida', 'dose': 0.085, 'teto': 0.14},
    'reflexo_anda': {'sinal': 'giro_imp', 'familia': 'giro', 'dose': 0.012, 'teto': 1e6},
    'reflexo_luz': {'sinal': 'caixa', 'familia': 'caixa', 'dose': 0.40, 'teto': 0.8},
    'fundo': {'sinal': 'baixo', 'familia': 'baixo', 'dose': 0.45, 'teto': 0.9},
}
suave, ruido = E.suave, E.ruido_de(30)
reage = lambda nome: E.reage(DOSE, nome)

# ================================================================ o rasgo ================================================================
# Medido em q: fracoes da largura da capa em pe, com o furo em (0,5; 0,7) e raio 0,25. Os outros formatos so mudam a moldura em volta (Folha.x0...y1).
# dono (20/12): "vamos mudar o formato do centro do enrrugamento". Nada converge num ponto: o plastico abre numa linha torta, na diagonal, na altura do olhar
FC, FR, U = np.array([0.5, 0.7]), 0.25, 4.0
E0, E1 = np.array([0.285, 0.765]), np.array([0.640, 0.585])
C0, LINHA = (E0 + E1) / 2, np.linalg.norm(E1 - E0)
EX = (E1 - E0) / LINHA
NX = np.array([-EX[1], EX[0]])
BORDA = np.array([(0.452, 0.372), (0.59, 0.392), (0.79, 0.42), (0.83, 0.585), (0.865, 0.74), (0.795, 0.865), (0.775, 1.005), (0.65, 0.975), (0.545, 1.01), (0.40, 0.98), (0.235, 1.0), (0.205, 0.85), (0.155, 0.71), (0.19, 0.605), (0.355, 0.53)])
NA, NU, NV, NR, MARG = len(BORDA), 56, 84, 130, 0.30
NC, NP = NA * (NU - 1), NU * (NV - 1)
SB = np.clip((BORDA - E0) @ EX / LINHA, 0, 1)   # em que altura da linha chega a fenda de cada ponta
MEIO = np.array([abs(SB[a] + SB[(a + 1) % NA] - 1) for a in range(NA)])     # 0 no meio da linha, 1 nas pontas
crista = lambda v, p=1.8: (1 - np.abs(2 * v - 1)) ** p
corre, cruza = lambda p: (p - C0) @ EX, lambda p: (p - C0) @ NX              # ao longo da linha e atraves dela
incha_em = lambda p: U * 0.062 * np.exp(-(corre(p) / 0.30) ** 2 - (cruza(p) / 0.20) ** 2)      # empurrado por tras, numa area larga


def no_palco(p, alto=0.0):
    p = np.asarray(p, float)
    return np.stack([(p[..., 0] - FC[0]) * U, -np.asarray(alto) * np.ones(p.shape[:-1]), (FC[1] - p[..., 1]) * U], -1)


def linha(s):
    """A linha do rasgo, em zigue-zague."""
    s = np.asarray(s, float)
    z = np.interp(s, (0, 0.13, 0.31, 0.45, 0.64, 0.80, 1), (0, 0.020, -0.020, 0.028, -0.018, 0.018, 0)) + (0.010 * (ruido(s * 14, 3) - 0.5) + 0.006 * (ruido(s * 45, 9) - 0.5)) * np.minimum(1, np.minimum(s, 1 - s) / 0.08)
    return E0 + (E1 - E0) * s[..., None] + NX * z[..., None]


class Folha:
    """O plastico: pontos, faces, relevo e os estados. `canto` = moldura da capa em q (x0, y0, x1, y1)."""

    def __init__(self, canto, lisos):
        self.x0, self.y0, self.x1, self.y1 = canto; self.lisos = lisos
        vv, uu = np.linspace(0, 0.9998, NV), np.linspace(0, 1, NU)
        fendas = []                                                # da linha do rasgo a cada ponta, tortas como plastico rasgado
        for i, b in enumerate(BORDA):
            d = linha(SB[i]) - b
            n = np.array([-d[1], d[0]]) / np.linalg.norm(d)
            torto = 0.030 * (ruido(vv * 4 + i * 7, i * 3.1) - 0.5) + 0.012 * (ruido(vv * 17 + i * 5, i) - 0.5) + 0.005 * (ruido(vv * 60, i * 1.7) - 0.5)
            fendas.append(b + d * vv[:, None] + n * (torto * np.minimum(1, vv / 0.06) * np.minimum(1, (1 - vv) / 0.10))[:, None])
        anel = np.concatenate([BORDA[i] + (BORDA[(i + 1) % NA] - BORDA[i]) * uu[:-1, None] for i in range(NA)])
        d = anel - C0                                              # o resto da folha: do rasgo ate depois da moldura
        with np.errstate(divide='ignore'):
            k = np.minimum(np.where(d[:, 0] > 0, self.x1 + MARG - C0[0], self.x0 - MARG - C0[0]) / d[:, 0], np.where(d[:, 1] > 0, self.y1 + MARG - C0[1], self.y0 - MARG - C0[1]) / d[:, 1])
        s = (np.linspace(0, 1, NR) ** 1.25)[:, None, None]
        folha = anel[None] * (1 - s) + (C0 + d * k[:, None])[None] * s
        abas = []
        for i in range(NA):
            j = (i + 1) % NA; f0, f1 = fendas[i], fendas[j]
            sobra = linha(SB[i] * (1 - uu) + SB[j] * uu) - (linha(SB[i]) * (1 - uu[:, None]) + linha(SB[j]) * uu[:, None])        # a ponta da aba segue a linha
            abas.append(f0[1:, None] * (1 - uu[None, :, None]) + f1[1:, None] * uu[None, :, None] + vv[1:, None, None] ** 3 * sobra[None])
        self.ab = np.stack(abas).reshape(NA, -1, 2)
        self.P = np.concatenate([folha.reshape(-1, 2), self.ab.reshape(-1, 2)])
        self.n1 = NR * NC
        i = np.arange(self.n1).reshape(NR, NC); j = np.roll(i, -1, 1)
        partes = [np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4)]
        for a in range(NA):
            g = np.concatenate([((a * (NU - 1) + np.arange(NU)) % NC)[None], self.n1 + a * NP + np.arange(NP).reshape(NV - 1, NU)])
            partes.append(np.stack([g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]], -1).reshape(-1, 4))
        # quanto cada ponto esta longe da beirada do rasgo
        rumo, raio = np.arctan2(*(self.P - C0).T[::-1]), np.hypot(*(self.P - C0).T); ra, rr = np.arctan2(*(anel - C0).T[::-1]), np.hypot(*(anel - C0).T); o = np.argsort(ra)
        self.longe = np.maximum(raio - np.interp(rumo, np.concatenate([ra[o] + g for g in (-2 * math.pi, 0, 2 * math.pi)]), np.tile(rr[o], 3)), 0)
        self.grosso, self.tenso = self.relevo(self.P), self.dobras(self.P)
        # cada aba: raio de dentro da espiral, atraso, tamanho antes do drop, fase; e a dobradica dela
        rd = random.Random(12)
        self.curva = [(rd.uniform(0.12, 0.17), rd.uniform(0.0, 0.10), rd.uniform(0.86, 1.14), rd.uniform(0, 6)) for _ in range(NA)]
        self.curva[NA - 2] = self.curva[NA - 1] = (0.07, 0.03, 1.0, 0.0)      # as duas ao lado do adesivo enrolam apertado, para nao passar por cima dele
        self.dobra = []
        for a in range(NA):
            v0, v1, meio = BORDA[a], BORDA[(a + 1) % NA], linha((SB[a] + SB[(a + 1) % NA]) / 2)
            ao = (v1 - v0) / np.linalg.norm(v1 - v0); de = np.array([-ao[1], ao[0]]); de = de if (meio - v0) @ de > 0 else -de
            alt = (self.ab[a] - v0) @ de * U
            self.dobra.append((v0, ao, de, alt.max(), (self.ab[a] - v0) @ ao * U, alt))
        V = self.forma(0)
        if not np.isfinite(V).all(): raise ValueError('ponta do rasgo na vertical ou na horizontal do meio')
        for f in partes:                                           # a frente olha para a camera (-Y): cada parte e conferida
            if np.median(np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]])[:, 1]) > 0: f[:] = f[:, ::-1].copy()
        self.F = np.concatenate(partes)

    def uv(self, p):
        return np.stack([(p[:, 0] - self.x0) / (self.x1 - self.x0), 1 - (p[:, 1] - self.y0) / (self.y1 - self.y0)], -1)

    def liso(self, x, y):                                          # em cima do titulo e do nome o plastico e esticado
        return 1 - sum(f * np.exp(-np.abs((x - cx) / w) ** p - np.abs((y - cy) / h) ** p) for cx, cy, w, h, p, f in self.lisos)

    @staticmethod
    def torto(x, y):
        return x + (ruido(x * 3.4, y * 3.4) - 0.5) * 0.045, y + (ruido(x * 3.4 + 40, y * 3.4 + 7) - 0.5) * 0.045

    def relevo(self, p):
        """O relevo grosso, que mexe a malha."""
        x, y = self.torto(p[:, 0], p[:, 1])
        z = 0.026 * ruido(x * 2.6 + 3, y * 2.6) + 0.007 * ruido(x * 7 + 9, y * 7)
        for k, (cx, cy) in enumerate(((self.x0, self.y0), (self.x1, self.y0), (self.x0, self.y1), (self.x1, self.y1))):
            dx, dy = np.abs(x - cx), np.abs(y - cy); r, g = np.hypot(dx, dy), np.arctan2(dy, dx)
            z = z + 0.017 * np.exp(-r / 0.19) * np.minimum(1, r / 0.04) * crista(ruido(g * 8.5 + (k % 2) * 9 + (k // 2) * 8.9, r * 1.4 + k % 2))
        return z * U * self.liso(p[:, 0], p[:, 1])

    @staticmethod
    def dobras(p):
        """As dobras que correm ao longo da linha do rasgo."""
        al, at = corre(p), cruza(p)
        torce = at + 0.055 * (ruido(al * 3.1 + 4, at * 2.0) - 0.5) + 0.16 * at * al
        return U * np.exp(-(at / 0.30) ** 2 - (al / 0.62) ** 4) * (0.021 * crista(ruido(torce * 12 + 20, al * 1.3 + 5), 2.2) + 0.007 * crista(ruido(torce * 29 + 3, al * 2.6)))

    def fino(self, lado=1920):
        """O relevo fino, que vai num mapa: vincos das beiradas, marcas soltas, casca."""
        L, A = self.x1 - self.x0, self.y1 - self.y0; k = lado / max(L, A)
        hx, hy = np.meshgrid(np.linspace(self.x0, self.x1, int(L * k)), np.linspace(self.y0, self.y1, int(A * k)))
        x, y = self.torto(hx, hy)

        def beirada(v):
            e, ao = np.maximum(v[0], 0), v[1]
            return 0.0105 * np.exp(-e / (0.05 + 0.10 * ruido(ao * 7, 3))) * crista(ruido(ao * 17 + 1.2 * ruido(e * 6, ao * 4), e * 1.6)) + 0.0022 * np.exp(-e / 0.035) * crista(ruido(ao * 38, e * 1.2)) + 0.007 * np.exp(-((e - 0.026) / 0.0045) ** 2)
        with ThreadPoolExecutor(4) as t: z = sum(t.map(beirada, ((x - self.x0, y), (self.x1 - x, y + 31), (y - self.y0, x + 57), (self.y1 - y, x + 83))))
        rv = np.random.default_rng(8)
        for k in range(int(round(5 * L * A))):
            px, py, a = self.x0 + L * rv.uniform(0.08, 0.92), self.y0 + A * rv.uniform(0.06, 0.96), rv.uniform(0, math.pi)
            u, v = (x - px) * math.cos(a) + (y - py) * math.sin(a), -(x - px) * math.sin(a) + (y - py) * math.cos(a)
            v = v + 0.03 * (ruido(u * 5 + k * 9, 0) - 0.5)
            z += 0.0045 * np.exp(-(v / 0.005) ** 2) * np.exp(-(u / rv.uniform(0.08, 0.22)) ** 2)
        z += 0.0011 * ruido(x * 34, y * 34) + 0.0020 * crista(ruido(x * 11 + 3, y * 11), 3.0)
        return z * self.liso(hx, hy) * U

    def forma(self, k):
        """Estado k: 0 a 8 estica; ate 40 a linha rasga do meio para as pontas; ate 100 o drop abre tudo (ABRE_S segundos)."""
        r = min(max(k - N_ESTICA, 0) / N_RASGA, 1.0) ** 0.7
        tau = ABRE_S * (min(max(k - CHEIO, 0), N_ABRE) / N_ABRE) ** 2
        alto = self.grosso + self.tenso * (0.15 + 0.5 * min(k / N_ESTICA, 1) + 0.7 * float(suave(r / 0.4)) + (0.5 * math.exp(-tau / 0.4) if tau > 0 else 0))
        fora = no_palco(self.P, alto)
        for a, (v0, ao, de, H0, lado, alt) in enumerate(self.dobra):
            dentro, atraso, tam, _ = self.curva[a]; ta = tau - atraso * 0.8
            abre = min(0.6, 0.5 * r * tam) * float(suave((1.3 * r - MEIO[a]) / 0.30))
            if ta > 0: abre += (1 - abre) * (1 - math.exp(-ta / 0.055))
            if abre <= 0.002: continue
            solta = 1.0 if ta <= 0 else 1 - 0.45 * float(suave(ta / 0.03)) * math.exp(-ta / 0.20) * math.cos(ta * 19)
            d0 = (1 - abre) * H0; comp = H0 - d0 + 0.02
            sg = np.linspace(0, comp, 260); passo = sg[1]
            cur = suave(sg / 0.10) / np.sqrt(dentro ** 2 + (comp - sg) * 0.055 / math.pi) * solta
            junta = lambda v: np.concatenate([[0], np.cumsum(v)])
            th = junta((cur[1:] + cur[:-1]) / 2 * passo); md = (th[1:] + th[:-1]) / 2
            m = alt > d0; sm = alt[m] - d0
            an, dd, zz = (np.interp(sm, sg, v) for v in (th, junta(np.cos(md) * passo), junta(np.sin(md) * passo)))
            fatia = slice(self.n1 + a * NP, self.n1 + (a + 1) * NP); h = alto[fatia][m]
            base = h * (0.25 + 0.75 * np.exp(-sm / 0.35))
            q = v0 + (ao * lado[m][:, None] + de * (d0 + dd - base * np.sin(an))[:, None]) / U
            fora[fatia][m] = no_palco(q, zz + base * np.cos(an))
        return fora

    def balanco(self):
        """Por ponto: (quanto a aba balanca, da dobradica para a ponta; ritmo; fase) e o mesmo para um segundo ritmo. Ritmos que nao se encaixam: o balanco nunca recomeca."""
        A, B = np.zeros((len(self.P), 3)), np.zeros((len(self.P), 3)); rd = random.Random(24)
        for a, (_, _, _, H0, _, alt) in enumerate(self.dobra):
            f = slice(self.n1 + a * NP, self.n1 + (a + 1) * NP); peso = np.clip(alt / H0, 0, 1) ** 1.3
            for M, q, r0, r1 in ((A, 0.026, 0.70, 1.30), (B, 0.015, 1.65, 2.35)): M[f, 0], M[f, 1], M[f, 2] = peso * q, rd.uniform(r0, r1) * 2 * math.pi, rd.uniform(0, 6.28)
        return A, B

    def grava(self, arquivo):
        n = CHEIO + N_ABRE + 1
        with open(arquivo, 'wb') as g:
            g.write(b'POINTCACHE2\0' + struct.pack('<iiffi', 1, len(self.P), 0.0, 1.0, n))
            for k in range(n): g.write(np.asarray(self.forma(k), dtype='<f4').tobytes())


# ================================================================ a cena ================================================================
def monta(ctx):
    sc, MAN = bpy.context.scene, ctx.lanc['man']
    E.painel(CANAIS, ctx.nivel)
    AC, FU, CO = (E.lin(MAN['luz'][k]) for k in ('acento', 'fundo', 'contra'))
    BRANCO = (1, 1, 1)
    PROP, L = MAN['altura'] / MAN['largura'], max(1.0, MAN['largura'] / MAN['altura'])
    PL = PLANTAS[ctx.formato]
    fx, fy, fr = PL['furo']
    P = E.Palco(PROP, (fx / L, fy / L), fr / L)                    # 1 unidade = raio do furo; a folha fica em y = 0
    k = FR / fr
    q = lambda x, y: (FC[0] + (x - fx) * k, FC[1] + (y - fy) * k)  # da planta para q
    F = Folha((*q(0, 0), *q(L, PROP * L)), [(*q(x, y), w * k, h * k, p, f) for x, y, w, h, p, f in PL['liso']])

    def malha_uv(nome, p, faces, v):
        o = K.obj(nome, K.malha(nome, v.tolist(), faces.tolist()), 'heroi', suave=True)
        o.data.uv_layers.new(name='uv').data.foreach_set('uv', F.uv(p)[faces.ravel()].astype(np.float32).ravel())
        return o

    # ---------------- a folha: estado escolhido pela musica, empurrao de dentro e onda da batida ----------------
    folha = malha_uv('LACRE', F.P, F.F, F.forma(0))
    arq = os.path.join(os.path.abspath(ctx.pasta), 'lacre.pc2').replace('\\', '/')
    F.grava(arq)
    c = folha.modifiers.new('ESTADO', 'MESH_CACHE')
    c.cache_format, c.filepath, c.interpolation, c.deform_mode, c.play_mode, c.time_mode = 'PC2', arq, 'LINEAR', 'OVERWRITE', 'CUSTOM', 'FRAME'
    K.driver(folha, 'modifiers["ESTADO"].eval_frame', '(%d+%d*sqrt(min(drop_t,%r)/%r)) if aceso else folha' % (CHEIO, N_ABRE, ABRE_S, ABRE_S))

    def plastico(o, p, longe, ponta=None, balanco=()):
        g = E.Geo('MOVE_' + o.name); C = g.conta
        for nome, v in (('incha', incha_em(p)), ('longe', longe), ('mexe', suave(longe / 0.03)), ('lugar', np.column_stack([p[:, 0], 0 * longe, p[:, 1]]))): E.atributo(o, nome, v)
        lg = g.campo('longe')

        def batida(x):
            """Uma onda do bumbo: nasce num ponto da beirada do rasgo e da a volta nele enquanto corre para fora. Mais forte = mais alta, mais larga e mais rapida."""
            de, dist = E.no(g.n, 'CombineXYZ'), E.no(g.n, 'VectorMath', operation='DISTANCE')
            for e in 'xz': g.l.new(g.valor(x + '_' + e, x + '_' + e), de.inputs[e.upper()])
            g.l.new(g.campo('lugar', 'FLOAT_VECTOR'), dist.inputs[0]); g.l.new(de.outputs[0], dist.inputs[1])
            anda = C('ADD', C('MULTIPLY', dist.outputs['Value'], 0.6), C('MULTIPLY', lg, 0.4))
            return C('MULTIPLY', g.pulso(anda, g.valor('VAI_' + x, '(0.80+0.45*%s_f)*%s_t' % (x, x)), g.valor('LARGA_' + x, '0.030+0.032*%s_f' % x)), g.valor('FORCA_' + x, reage('onda_' + x) + '*aceso*exp(-%s_t/0.30)' % x))
        # a onda do drop, grande, em toda a volta; e as do bumbo, duas que se revezam: uma acaba de morrer enquanto a outra corre
        ondas = C('ADD', C('MULTIPLY', g.pulso(lg, g.valor('VARRE', '1.3*golpe_t'), 0.075), g.valor('SOLTA', '0.16*aceso*r_drop*exp(-golpe_t/0.35)')),
                  C('ADD', batida('a'), batida('b')))
        alto = C('ADD', C('MULTIPLY', g.campo('incha'), g.valor('INCHA', 'incha')), C('MULTIPLY', ondas, g.campo('mexe')))
        for i, M in enumerate(balanco):                            # as abas abertas, no vento
            E.atributo(o, 'aba%d' % i, M); s = E.no(g.n, 'SeparateXYZ'); g.l.new(g.campo('aba%d' % i, 'FLOAT_VECTOR'), s.inputs[0])
            alto = C('ADD', alto, C('MULTIPLY', C('MULTIPLY', s.outputs[0], g.valor('SOPRA%d' % i, 'min(1,3*vento)')), C('SINE', C('ADD', C('MULTIPLY', s.outputs[1], g.valor('VENTO%d' % i, 'vento')), s.outputs[2]))))
        if ponta is not None:                                      # a ponta do adesivo que solta, no vento
            E.atributo(o, 'ponta', ponta)
            alto = C('ADD', alto, C('MULTIPLY', g.campo('ponta'), g.valor('PONTA', '1+0.18*sin(frame/15.0)')))
        g.move(o, desloca=g.vezes((0, -1, 0), alto))

    plastico(folha, F.P, F.longe, balanco=F.balanco())
    s = folha.modifiers.new('GROSSURA', 'SOLIDIFY')
    s.thickness, s.offset, s.material_offset, s.material_offset_rim = 0.011, -1, 1, 2
    for onde in ('show_render', 'show_viewport'):                  # antes do furo a folha e inteira: sem a beirada dos cortes
        K.driver(folha, 'modifiers["GROSSURA"].' + onde, '1 if rasgo+aceso>0 else 0')

    # ---------------- a impressao: o que esta dentro do adesivo vai para ele; o resto, para o cartao ----------------
    camadas = [(c, E.camada(ctx.lanc['kit'], c)) for c in MAN['camadas'] if c['papel'] in ('titulo', 'forma', 'texto_miudo')]
    H, W = camadas[0][1].shape[:2]
    sx, sy, sr = PL['selo']

    def no_adesivo(c, p):
        a = p[::8, ::8, 3]
        if c['id'] == 'cartao' or a.sum() == 0: return False
        ys, xs = np.mgrid[0:a.shape[0], 0:a.shape[1]] * 8 * L / W
        return math.hypot((xs * a).sum() / a.sum() - sx, (ys * a).sum() / a.sum() - sy) < sr
    dele = [no_adesivo(*x) for x in camadas]
    yy, xx = np.mgrid[0:H, 0:W] * L / W
    qx, qy = q(xx, yy)
    # o artista impresso vira um vulto: desfocado e quase da cor do papel, como visto atraves do plastico
    so = np.exp(-(((qx - 0.5) / 0.215) ** 4 + ((qy - 0.735) / 0.335) ** 4))[..., None].astype(np.float32)
    cartao = next(p for c, p in camadas if c['id'] == 'cartao')
    nub = np.stack([E.borra(cartao[..., j], max(1, int(round(0.048 * fr * W / L)))) for j in range(3)], -1)
    papel = np.array([int(MAN['luz']['acento'].lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32) * 0.82 + 0.02
    cartao[..., :3] = cartao[..., :3] * (1 - so) + (papel * 0.42 + nub * 0.58) * so
    del xx, yy, qx, qy, so, nub
    IMP = E.vira_imagem('IMPRESSO', E.imprime((p, c['opacidade']) for (c, p), d in zip(camadas, dele) if not d))
    rel = F.fino()
    REL = bpy.data.images.new('RELEVO', rel.shape[1], rel.shape[0], alpha=False, float_buffer=True, is_data=True)
    REL.pixels.foreach_set(np.repeat(rel[::-1, :, None], 4, 2).astype(np.float32).ravel()); REL.pack()

    def com_relevo(n, l, bs, forca=1.0):
        r, bp = E.no(n, 'TexImage', image=REL, interpolation='Cubic', extension='EXTEND'), E.no(n, 'Bump')
        bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = forca, 1.0
        l.new(r.outputs['Color'], bp.inputs['Height']); l.new(bp.outputs[0], bs.inputs['Normal'])
        return bp.outputs[0]

    m, n, l, bs = E.material('FRENTE', rug=0.55)
    tx, sat = E.no(n, 'TexImage', image=IMP, interpolation='Cubic', extension='EXTEND'), E.no(n, 'HueSaturation')
    sat.inputs['Saturation'].default_value = 1.35
    l.new(tx.outputs['Color'], sat.inputs['Color']); l.new(sat.outputs[0], bs.inputs['Base Color'])
    # em cima do titulo e do nome o brilho quase some: o reflexo corre pela capa e nao apaga a leitura
    E.atributo(folha, 'leitura', F.liso(F.P[:, 0], F.P[:, 1]))
    bs.inputs['Coat Roughness'].default_value = 0.07
    l.new(E.faixa(n, l, E.no(n, 'Attribute', attribute_name='leitura').outputs['Fac'], (0.30, 0.85), (0.10, 1.0)), bs.inputs['Coat Weight'])
    l.new(com_relevo(n, l, bs), bs.inputs['Coat Normal'])
    # a luz de dentro atravessa o plastico em volta da linha do rasgo
    E.atributo(folha, 'brilho', np.exp(-(corre(F.P) / 0.30) ** 2 - (cruza(F.P) / 0.15) ** 2))
    at, on, mx = E.no(n, 'Attribute', attribute_name='brilho'), E.no(n, 'Value', name='ATRAVESSA'), E.no(n, 'Mix', data_type='RGBA')
    mx.inputs[0].default_value, mx.inputs[7].default_value = 0.35, (*E.mistura(CO, AC, 0.35), 1)
    l.new(tx.outputs['Color'], mx.inputs[6]); l.new(mx.outputs[2], bs.inputs['Emission Color'])
    l.new(E.conta(n, l, 'MULTIPLY', at.outputs['Fac'], on.outputs[0]), bs.inputs['Emission Strength'])
    K.driver(m.node_tree, 'nodes["ATRAVESSA"].outputs[0].default_value', '(1-aceso)*(0.05+0.75*incha)')
    VERSO, n, l, bs = E.material('VERSO', (0.82, 0.84, 0.83), 0.24)          # por dentro, a embalagem e prateada
    bs.inputs['Metallic'].default_value = 1.0
    com_relevo(n, l, bs, 0.6)
    for x in (m, VERSO, E.material('CORTE', (0.86, 0.92, 0.89), 0.5)[0]): folha.data.materials.append(x)      # CORTE: a beirada rasgada, esbranquicada

    # ---------------- adesivo, com uma ponta soltando ----------------
    if any(dele):
        qs, SR, NS = np.array(q(sx, sy)), 1.25 * sr * k, 70
        gx, gy = np.meshgrid(np.linspace(-SR, SR, NS), np.linspace(-SR, SR, NS)); d = np.stack([gx.ravel(), gy.ravel()], -1); ps = qs + d
        i = np.arange(NS * NS).reshape(NS, NS)
        alto = E.borra((F.relevo(ps) + 0.65 * F.dobras(ps)).reshape(NS, NS), 3).ravel() + 0.040
        ades = malha_uv('ADESIVO', ps, np.stack([i[1:, :-1], i[1:, 1:], i[:-1, 1:], i[:-1, :-1]], -1).reshape(-1, 4), no_palco(ps, alto))
        longe = np.maximum(0, np.array([np.min(np.linalg.norm(BORDA - p, axis=1)) for p in ps]))
        plastico(ades, ps, longe, 0.15 * (np.maximum(0, d @ np.array([-0.62, -0.78]) / SR * 0.15 - 0.055) / 0.07) ** 2)
        m, n, l, bs = E.material('ADESIVO', rug=0.35)
        tx = E.no(n, 'TexImage', image=E.vira_imagem('ADESIVO', E.imprime((p, c['opacidade']) for (c, p), x in zip(camadas, dele) if x)), interpolation='Cubic', extension='CLIP')
        l.new(tx.outputs['Color'], bs.inputs['Base Color'])
        l.new(E.faixa(n, l, tx.outputs['Alpha'], (0.80, 0.97), (0.0, 1.0)), bs.inputs['Alpha'])      # so o adesivo: a sombra pintada sai, aqui ela e de verdade
        bs.inputs['Coat Weight'].default_value, bs.inputs['Coat Roughness'].default_value = 0.8, 0.12
        ades.data.materials.append(m)
    del camadas, cartao

    # ---------------- o que estava lacrado: o artista e o fundo na cor contraria ----------------
    im = bpy.data.images.load(ctx.lanc['foto']); razao, b = im.size[0] / im.size[1], E.tinta(E.pixels(im)[..., 3], True); bpy.data.images.remove(im)
    lw = 0.364 / b['cabeca']; em = fr / FR / L                     # largura da foto em q; em = de q para fracao da largura da capa
    falta = 0.62 / ((b['y1'] - b['y0']) * lw / razao)              # como na capa: figura curta cresce ate sumir atras da beirada de baixo, sem ficar solta no ar
    if falta > 1: lw *= min(falta, 1.7, max(1.0, 0.70 / ((b['x1'] - b['x0']) * lw)))
    artista = E.busto(P, ctx.lanc['foto'], (fx / L - b['eixo'] * lw * em, fy / L + (0.442 - b['y0'] * lw / razao - FC[1]) * em, lw * em, lw / razao * em), b, 0.30, 0.12, 0.95, (0.97, 1.0))
    m, n, l, bs = E.material('FUNDO', CO, 0.85)
    bs.inputs['Emission Color'].default_value, bs.inputs['Emission Strength'].default_value = (*CO, 1), 0.10
    parede = K.obj('FUNDO', K.malha('FUNDO', [(-8, 2.9, -8), (8, 2.9, -8), (8, 2.9, 8), (-8, 2.9, 8)], [(0, 1, 2, 3)], m), 'heroi')

    # ---------------- pedacos de plastico que voam em cada drop: uma malha so ----------------
    rd, gr, casa = random.Random(5), np.random.default_rng(5), np.array(P.cam)
    V, Fp, At = [], [], {x: [] for x in ('centro', 'vel', 'eixo', 'gira')}
    freio = 0.55; tau = np.linspace(0, 3, 73); anda = freio * (1 - np.exp(-tau / freio)); saem = 0
    for _ in range(80):
        tam, an, r_ = 0.05 + 0.20 * rd.random() ** 1.5, np.sort(gr.uniform(0, 2 * math.pi, 7)), gr.uniform(0.45, 1.0, 7)
        cont, curva = np.stack([np.cos(an) * r_, np.sin(an) * r_], -1), rd.uniform(0.5, 1.3)
        a = rd.uniform(0, 2 * math.pi); sai = np.array([math.cos(a), 0, math.sin(a) * 1.1])
        p0, v_ = no_palco(C0) + sai * rd.uniform(1.0, 1.5) + (0, -0.25, 0), sai * rd.uniform(1.4, 4.2) + (0, -rd.uniform(0.6, 5.5), 0.5)
        eixo, gira = gr.normal(size=3), gr.uniform(4, 14) * gr.choice((-1, 1))
        # regra do rosto: pedaco que cruze a cabeca, visto da camera principal, nao entra
        voo = p0 + v_ * anda[:, None] - np.array([0, 0, 0.55]) * (tau ** 2)[:, None]; f = (0.75 - casa[1]) / np.maximum(voo[:, 1] - casa[1], 0.05)
        x_, z_ = casa[0] + (voo[:, 0] - casa[0]) * f, casa[2] + (voo[:, 2] - casa[2]) * f
        if ((((x_ / (0.80 + tam * f)) ** 2 + ((z_ - 0.05) / (1.08 + tam * f)) ** 2) < 1) & (voo[:, 1] > casa[1])).any(): saem += 1; continue
        o = len(V); vs = [(0.0, 0.0)] + [tuple(c * z) for z in (0.5, 1.0) for c in cont]
        V += [(x * tam, curva * x * x * 0.6 * tam, y * tam) for x, y in vs]
        for j in range(7):
            j2 = (j + 1) % 7; Fp += [(o, o + 1 + j, o + 1 + j2), (o + 1 + j, o + 8 + j, o + 8 + j2, o + 1 + j2)]
        for x, v in (('centro', p0), ('vel', v_), ('eixo', eixo / np.linalg.norm(eixo)), ('gira', gira)): At[x] += [v] * len(vs)
    peds = K.obj('PEDACOS', K.malha('PEDACOS', V, Fp), 'heroi', suave=True)
    for x, v in At.items(): E.atributo(peds, x, np.array(v))
    g = E.Geo('VOO'); C = g.conta
    ANDA, rot = g.valor('ANDA', '%r*(1-exp(-golpe_t/%r))' % (freio, freio)), E.no(g.n, 'VectorRotate', rotation_type='AXIS_ANGLE')
    pos = g.n.new('GeometryNodeInputPosition')
    g.l.new(g.vezes(pos.outputs[0], g.valor('VIVO', '1 if aceso and 0.01<golpe_t<4 else 0')), rot.inputs['Vector'])
    g.l.new(g.campo('eixo', 'FLOAT_VECTOR'), rot.inputs['Axis'])
    g.l.new(C('MULTIPLY', g.campo('gira'), C('ADD', ANDA, 0.3)), rot.inputs['Angle'])
    cai = g.vezes((0, 0, -1), g.valor('QUEDA', '0.55*min(golpe_t,4)*min(golpe_t,4)'))
    g.move(peds, posicao=g.soma(g.soma(g.campo('centro', 'FLOAT_VECTOR'), g.vezes(g.campo('vel', 'FLOAT_VECTOR'), ANDA)), g.soma(cai, rot.outputs[0])))
    s = peds.modifiers.new('GROSSURA', 'SOLIDIFY'); s.thickness, s.offset, s.material_offset, s.material_offset_rim = 0.008, -1, 1, 1
    m, n, l, bs = E.material('PEDACO', AC, 0.4)
    bs.inputs['Coat Weight'].default_value, bs.inputs['Coat Roughness'].default_value = 1.0, 0.08
    peds.data.materials.append(m); peds.data.materials.append(VERSO)

    # ---------------- luz: caixas de estudio que o plastico reflete; dentro, luz limpa no rosto ----------------
    grupos = {x: bpy.data.collections.new(x) for x in ('FORA', 'DENTRO', 'SO_ARTISTA')}
    for o in K.colecao('heroi').objects: grupos['DENTRO' if o in (artista, parede) else 'FORA'].objects.link(o)
    grupos['SO_ARTISTA'].objects.link(artista)
    # as tiras rodam devagar em volta da capa: os reflexos correm pelas dobras e ganham impulso na batida, sempre para a frente
    RODA = K.obj('RODA', None, 'luzes')
    K.driver(RODA, 'rotation_euler', 'giro_vel*r_velocidade+' + reage('reflexo_anda'), idx=1)
    # o -0.08 tira o piso de K.luz
    ACESA = '(0.80+aceso*(0.18+0.20*kick*r_batida+0.50*drop*r_drop))-0.08'
    for nome, cor, w, pos_, tam in (('CHAVE', (1, 0.97, 0.92), 300, (-3.4, -6.0, 4.6), (2.6, 2.6)), ('TIRA_E', BRANCO, 230, (-4.0, -4.2, 0.4), (0.35, 5.5)), ('TIRA_D', (0.92, 0.98, 1), 200, (3.8, -5.2, 1.2), (0.45, 5.0)),
                                  ('TIRA_ALTO', (1, 0.96, 0.98), 150, (0.6, -4.8, 5.2), (5.0, 0.35)), ('ROSA', E.lin('#ffb0d8'), 7, (2.0, -5.0, -4.6), (3.2, 0.12))):
        o = K.luz(nome, 'AREA', pos_, (0, 0, -0.2), cor, ACESA + ('' if nome == 'CHAVE' else '+' + reage('reflexo_luz')), w, tam)
        o.light_linking.receiver_collection = grupos['FORA']
        if nome != 'CHAVE': o.parent = RODA
    DENTRO = '(0.45+0.55*max(aceso,0.6*rasgo)+aceso*(0.08*kick*r_batida+0.55*drop*r_drop))-0.08'
    for nome, cor, w, pos_, tam, quem in (('ROSTO_CHAVE', (1, 0.95, 0.88), 470, (-2.4, -4.6, 2.3), (1.6, 1.6), 'DENTRO'), ('ROSTO_ENCHE', (0.90, 0.95, 1), 130, (2.8, -4.4, 0.4), (2.2, 2.2), 'DENTRO'),
                                         ('FUNDO_LUZ', E.mistura(CO, BRANCO, 0.35), 260, (0.0, 1.5, 3.6), (5.0, 0.8), 'DENTRO'), ('RECORTE', E.mistura(CO, BRANCO, 0.4), 120, (2.6, 2.3, 1.2), (0.5, 2.5), 'SO_ARTISTA')):
        o = K.luz(nome, 'AREA', pos_, (0, 1.6, 0.1) if nome != 'FUNDO_LUZ' else (0, 2.9, 0.4), cor, DENTRO + ('+aceso*' + reage('fundo') if nome in ('FUNDO_LUZ', 'RECORTE') else ''), w, tam)
        o.light_linking.receiver_collection, o.light_linking.blocker_collection = grupos[quem], grupos['SO_ARTISTA']
    c = no_palco(C0)
    o = K.luz('VAZA', 'POINT', (c[0], 0.42, c[2]), None, E.mistura(CO, BRANCO, 0.3), '26+60*incha*(1-aceso)+aceso*(8+30*kick*r_batida+110*drop*r_drop)-0.08', 1, (0.25,))      # acende a borda do rasgo por dentro
    o.light_linking.receiver_collection = grupos['FORA']
    for o in K.colecao('luzes').objects: o.visible_camera = False
    K.mundo(E.mistura(FU, (0.02, 0.03, 0.03), 0.5))
    # poeira do motor, uma nuvem de cada lado: nada flutua entre a camera e o rosto. O motor mede em metros; aqui 1 = raio do furo
    pai = K.obj('POEIRA', None, 'poeira'); pai.scale = (0.1,) * 3
    for lado, cor in ((-1, BRANCO), (1, E.mistura(CO, BRANCO, 0.3))): K.poeira((lado * 24.0, -22.0, 0.0), 120, 11.0, cor, 0.5, 7 + lado)
    for o in K.colecao('poeira').objects: o.parent = pai if o != pai else None

    # ---------------- a musica ----------------
    F_ = Filme(ctx, dict(cam=tuple(P.cam), d=P.d, lente=P.lente, kk=PL['lente'], **{x: no_palco(q(*PL[x][:2])) for x in ('nome', 'selo', 'titulo')}))
    F_.cameras(); F_.saem = saem
    E.grava(F_.C)
    for o in (folha, peds, RODA): o.cycles.use_motion_blur, o.cycles.motion_steps = True, 3
    sc.view_settings.look, sc.view_settings.exposure = 'AgX - Very High Contrast', 0.22
    return F_


# ================================================================ a musica: a historia do rasgo e onde cada camera olha ================================================================
class Filme(E.Filme):
    CANAIS, DE_FRENTE, FACE = CANAIS, ('furo', 'chega', 'capa', 'rosto', 'aba'), (0, 0.75, 0)
    saem = 0

    def __init__(self, ctx, D):
        super().__init__(ctx, D)
        u, em = CC.tempo(self.m), CC.contagem(self.m, self.td)
        self.FURA = max(em(-4), 0.4 * self.td)                     # fura 4 tempos antes do drop; as caixas rasgam o resto
        self.ESTICA = next((x for x in self.m['tempos1'] if 0.25 <= x <= self.FURA - u), 0.5 * self.FURA)
        self._planos(CC.plano(self.m, abre=(CC.MACRO, self.ESTICA)))
        self._historia()

    def _planos(self, cs):
        """A politica diz quando e principal ou nao; aqui se diz o que a camera ve no Lacre."""
        ab, rap, pos = self.partes(cs); fora, vez = [], 0
        for x, c, mot in ab:
            if mot == 'momento': tipo = 'ruga'                      # abre rente ao plastico, que estica
            elif c == CC.PRINCIPAL: tipo = 'lacrada'
            elif c == CC.BAIXA: tipo = 'titulo'
            else: tipo = ('selo', 'ruga')[vez % 2]; vez += 1
            fora.append((tipo, self.quadro(x), c))
        fora += [(t, self.quadro(x), c) for (x, c, _), t in zip(rap, ('selo', 'furo', 'chega')[-len(rap):] if rap else ())]
        fora += [({CC.PRINCIPAL: 'capa', CC.BAIXA: 'rosto', CC.MACRO: 'aba'}[c], self.quadro(x) + (k == 0), c) for k, (x, c, _) in enumerate(pos)]
        self.fecha(fora)
        # sem cortes rapidos na subida, quem estiver no ar quando o plastico fura vai para o close; plano comprido se divide 2 tempos antes do furo
        f, antes = self.quadro(self.FURA), self.quadro(self.FURA - 2 * CC.tempo(self.m)); novos = []
        for t, a, z, c in self.planos:
            if a <= f <= z and t in ('ruga', 'selo', 'titulo', 'lacrada'):
                if antes - a >= 1.2 * self.fps: novos.append((t, a, antes - 1, c)); a, c = antes, CC.BAIXA if c != CC.BAIXA else CC.MACRO
                t = 'furo'
            novos.append((t, a, z, c))
        self.planos = novos

    def _historia(self):
        t, on, dt24 = self.t, self.depois, 24 / self.fps
        c = self.C = self.comuns(); fu = self.FURA; k = self.quadro(fu) - 1
        solta = lambda x, s: np.where(t < x, 0, 1 - np.exp(-np.maximum(t - x, 0) / s))
        # estica um pouco mais em cada tempo 1, e nunca volta: a tensao cresce ate furar
        passos = [x for x in self.m['tempos1'] if self.ESTICA + 0.1 < x < fu - 0.1]
        est = solta(self.ESTICA, 0.10) * (0.5 if passos else 1.0) + sum((solta(x, 0.10) for x in passos), 0 * t) * (0.5 / max(1, len(passos)))
        est = np.minimum(est / max(est[k], 1e-6), 1.0)
        # o rasgo so cresce: um estouro quando fura e um tranco em cada caixa; no drop esta inteiro
        feito = np.cumsum((t >= fu) * (1 - on) * (0.15 + 3 * c['caixa'])); feito = np.clip(feito / max(feito[self.QD - 1], 1e-9), 0, 1)
        r = 0.35 * solta(fu, 0.04) + 0.65 * feito
        r = np.where(on > 0, 1.0, np.where(t < fu, 0.0, np.clip(r, 0, 1)))
        c['rasgo'], c['folha'] = r, N_ESTICA * est + N_RASGA * r
        chega = lambda x, s: np.where(t < x, np.exp(-np.maximum(x - t, 0) / s), 0)
        antes = 0.75 * est * (1 - 0.45 * suave((t - fu) / 0.5)) + 0.55 * chega(fu, 0.16) + 0.55 * np.where(t >= fu, np.exp(-np.maximum(t - fu, 0) / 0.12), 0) + 0.8 * chega(self.td, 0.22)
        c['incha'] = np.clip(antes, 0, 1.5) * (1 - on) + on * 0.9 * np.exp(-c['drop_t'] / 0.06)
        # as ondas do bumbo: batidas pares numa, impares na outra, cada uma com a forca que a musica deu. A origem salta pela razao aurea: nunca repete a sequencia
        volta = np.concatenate([BORDA, BORDA[:1]]); bs = [(i, x, f) for i, (x, f) in enumerate(self.golpes) if x > self.td + 0.3]
        for x in 'ab': c[x + '_t'], c[x + '_f'], c[x + '_x'], c[x + '_z'] = np.full(self.NF, 99.0), 0 * t, 0 * t + C0[0], 0 * t + C0[1]
        for i, quando, f in bs:
            x, m, s = 'ab'[i % 2], t >= quando - 1e-6, (i * 0.6180339887 % 1) * NA; k = int(s); de = volta[k] + (volta[k + 1] - volta[k]) * (s - k)
            c[x + '_t'][m], c[x + '_f'][m], c[x + '_x'][m], c[x + '_z'][m] = t[m] - quando, f, de[0], de[1]
        # o vento e os reflexos so avancam: a batida da impulso, nunca puxa para tras (dono, 23/12)
        c['vento'] = np.cumsum((t >= self.td + ABRE_S) * (0.22 + 0.55 * c['kick'])) / self.fps
        c['giro_vel'], c['giro_imp'] = np.cumsum(np.where(on > 0, 0.0025, 0.0018)) * dt24, np.cumsum(c['kick'] * on) * dt24

    def pose(self, tipo, a, z):
        D, kk = self.D, self.D['kk']; p, LC = lambda *x: np.array(x, float), D['lente']
        casa = np.array(D['cam'], float)
        lado = -1 if sum(t == 'aba' for t, x, _, _ in self.planos if x < a) % 2 else 1
        em, reta = self.linha, E.reta
        O = p(0, 0, 0); hz = p(casa[0], 0, casa[2])
        if tipo == 'ruga': N = D['nome'] - p(0.18, 0, 0); return reta(1.4, N + (0.98, -2.3, 0.96), N + (0.30, -2.7, 0.38), N + (-0.01, -0.1, 0.01), N + (-0.40, -0.1, -0.30), N + (0.35, -0.1, 0.48), N + (-0.40, -0.1, -0.30), 58 * kk, rola=(-0.10, -0.03))
        if tipo == 'selo': S = D['selo']; return reta(1.6, S + (-1.15, -2.9, -0.51), S + (-0.65, -3.2, -0.26), S + (0.08, -0.1, -0.02), S + (0.12, -0.1, -0.10), S + (-0.12, -0.1, 0.12), S + (0.08, -0.1, -0.08), 72 * kk, rola=(0.08, 0.02))
        if tipo == 'titulo': T = D['titulo']; return reta(2.0, T + (-1.7, -2.2, -0.9), T + (-0.8, -2.7, -0.6), T + (-0.55, 0, 0), T + (0.35, 0, 0.05), T + (-0.6, 0, 0), T + (0.3, 0, 0), 50 * kk, rola=(0.05, 0))
        if tipo == 'furo': return reta(1.6, em(-4.3, 0.38, 0.10), em(-4.0, 0.20, 0.05), no_palco(C0), no_palco(C0), no_palco(C0, 0.2), em(0.6), 88 * kk, rola=(0.06, 0))
        if tipo == 'chega': return reta(2.6, em(-4.7, 0.35, 0.08), casa, p(0, 0, -0.05), hz, no_palco(C0, 0.2), O, LC * 1.15, LC, (0.05, 0), 9, curva=lambda u: u ** 2.2)
        if tipo == 'lacrada': return reta(4.5, casa, casa + (0.06, 0.04 * D['d'], 0.03), hz, hz + (0, 0, 0.03), O, O, LC, ritmo='SINE')
        # a principal anda devagar (dono, 22/12): quase nada para a frente, a moldura fica no quadro
        if tipo == 'capa': return reta(4.5, casa, casa + (-min(0.40, 0.045 * (z - a) / self.fps), 0.03 * D['d'], 0.03), hz, hz + (0, 0, 0.02), p(0, 0.3, 0), p(0, 0.3, 0), LC, ritmo='SINE')
        if tipo == 'rosto': return reta(1.4, em(-5.4, 0.32), em(-4.5, -0.15), p(0.05, 0, -0.04), p(-0.02, 0, 0), p(0, 0.6, 0), p(0, 0.6, 0), LC, ritmo='SINE')      # a beirada rasgada, desfocada, emoldura
        return reta(1.6, em(-3.9, 0.26 * lado, -0.20), em(-3.6, 0.28 * lado, 0.22), p(1.44 * lado, 0, -0.75), p(1.46 * lado, 0, 0.30), p(1.35 * lado, -0.2, -0.75), p(1.38 * lado, -0.2, 0.30), 120 * kk)      # 'aba': o prateado de perto, com o rosto fora do quadro

    def estados(self):
        """Seis quadros que contam o filme (preview_stills)."""
        meio = lambda tipos: next(((a + z) // 2 for t, a, z, _ in self.planos if t in tipos), None)
        cheia = next(((a + min(z, a + 4 * self.fps)) // 2 for t, a, z, _ in self.planos if t == 'capa'), self.NF)
        return {'1_calma': self.quadro(self.ESTICA + 0.3), '2_kick': meio(('lacrada', 'selo')) or self.quadro(self.td * 0.5), '3_caixa': self.quadro(self.FURA + 0.25),
                '4_hat': min(self.NF, self.QD + max(2, int(0.12 * self.fps))), '5_baixo': cheia, '6_drop': meio(('rosto', 'aba')) or self.NF}

    def resumo(self):
        return 'estica em %.2f s, fura em %.2f s; revelacao em %.2f s; planos %s; rosto a no maximo %.1f graus; %d pedacos ficaram de fora por cruzar o rosto' % (
            self.ESTICA, self.FURA, self.td, ' '.join('%s@%.2f' % (p[0], (p[1] - 1) / self.fps) for p in self.planos), self.graus, self.saem)
