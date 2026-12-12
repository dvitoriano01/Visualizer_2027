// Gera a fixture de referencia do warp do FX Lab (Zentraw_2027/labs/fx-lab/core/warp.mjs, SOMENTE LEITURA) para o texto_fx.py.
//   node gerar_fixture_warp.mjs [--warp <caminho/warp.mjs>] [--saida <fixture.json>]            -> fixture de pontos (JSON)
//   node gerar_fixture_warp.mjs --imagem <alfa.f32> <N> <pasta_saida> [--warp ...]              -> imagem (N x N float32, alfa do texto) deformada com
//        a MESMA amostragem do warpPass do cpu-pipeline.mjs (bilinear, origem no canto do pixel), um arquivo <caso>.f32 por caso
// Convencao do FX Lab: coordenadas normalizadas [-1,1], eixos de TELA (y para baixo), mapeamento INVERSO: (px,py) do destino -> (sx,sy) da origem.
import { pathToFileURL } from 'node:url';
import { writeFileSync, readFileSync, mkdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { resolve } from 'node:path';

const argv = process.argv.slice(2);
const opt = (nome, padrao) => { const i = argv.indexOf(nome); return i >= 0 ? argv[i + 1] : padrao; };
const AQUI = import.meta.dirname;
const WARP = resolve(opt('--warp', 'F:/Projetos_2/Zentraw_2027/labs/fx-lab/core/warp.mjs'));
const { warpFast } = await import(pathToFileURL(WARP).href);

// Casos: familia de arcos (arc, arch, arcLower/Upper, shellLower/Upper), formato do bloco `warp` da receita fxlab.text_recipe.v1.
export const CASOS = [
  { nome: 'arc_b+0.45_pro', warp: { type: 'arc', bend: 0.45, h: 0, v: 0, orientation: 'horizontal', profile: 'pro' } },
  { nome: 'arc_b-0.30_pro', warp: { type: 'arc', bend: -0.30, h: 0, v: 0, orientation: 'horizontal', profile: 'pro' } },
  { nome: 'arc_b+0.30_h+0.4_v-0.3', warp: { type: 'arc', bend: 0.30, h: 0.4, v: -0.3, orientation: 'horizontal', profile: 'pro' } },
  { nome: 'arc_b+0.35_vertical', warp: { type: 'arc', bend: 0.35, h: 0, v: 0, orientation: 'vertical', profile: 'pro' } },
  { nome: 'arc_b+0.40_vertical_h-0.5_v+0.5', warp: { type: 'arc', bend: 0.40, h: -0.5, v: 0.5, orientation: 'vertical', profile: 'pro' } },
  { nome: 'arc_b+0.45_v4_h+0.2', warp: { type: 'arc', bend: 0.45, h: 0.2, v: 0, orientation: 'horizontal', profile: 'v4' } },
  { nome: 'arch_b+0.45_pro', warp: { type: 'arch', bend: 0.45, h: 0, v: 0, orientation: 'horizontal', profile: 'pro' } },
  { nome: 'arch_b-0.35_pro_h+0.4_v-0.3', warp: { type: 'arch', bend: -0.35, h: 0.4, v: -0.3, orientation: 'horizontal', profile: 'pro' } },
  { nome: 'arch_b+0.40_vertical', warp: { type: 'arch', bend: 0.4, h: 0, v: 0, orientation: 'vertical', profile: 'pro' } },
  { nome: 'arch_b+0.45_v4_h+0.2', warp: { type: 'arch', bend: 0.45, h: 0.2, v: 0, orientation: 'horizontal', profile: 'v4' } },
  { nome: 'arcLower_b+0.45_pro', warp: { type: 'arcLower', bend: 0.45, h: 0, v: 0, orientation: 'horizontal', profile: 'pro' } },
  { nome: 'arcUpper_b-0.40_pro_h+0.3', warp: { type: 'arcUpper', bend: -0.4, h: 0.3, v: 0, orientation: 'horizontal', profile: 'pro' } },
  { nome: 'shellLower_b+0.45_pro', warp: { type: 'shellLower', bend: 0.45, h: 0, v: 0, orientation: 'horizontal', profile: 'pro' } },
  { nome: 'shellLower_b+0.40_pro_h+0.4_v-0.3', warp: { type: 'shellLower', bend: 0.4, h: 0.4, v: -0.3, orientation: 'horizontal', profile: 'pro' } },
  { nome: 'shellLower_b+0.35_vertical', warp: { type: 'shellLower', bend: 0.35, h: 0, v: 0, orientation: 'vertical', profile: 'pro' } },
  { nome: 'shellUpper_b+0.45_pro', warp: { type: 'shellUpper', bend: 0.45, h: 0, v: 0, orientation: 'horizontal', profile: 'pro' } },
  { nome: 'shellUpper_b-0.35_pro_h-0.4_v+0.3', warp: { type: 'shellUpper', bend: -0.35, h: -0.4, v: 0.3, orientation: 'horizontal', profile: 'pro' } },
  { nome: 'shellUpper_b+0.40_vertical_h-0.5_v+0.5', warp: { type: 'shellUpper', bend: 0.4, h: -0.5, v: 0.5, orientation: 'vertical', profile: 'pro' } },
];

const N_GRADE = 13, LIM_GRADE = 1.2;   // grade 13x13 em [-1.2,1.2] (inclui fora do envelope para exercitar o clamp)
const N_CENTROS = 32;                  // centros de pixel de um canvas 32x32 (nx = (i+0.5)/32*2-1), para comparar com o shader renderizado

if (argv.includes('--imagem')) {
  const k = argv.indexOf('--imagem');
  const [arq, n, pasta] = [argv[k + 1], parseInt(argv[k + 2], 10), argv[k + 3]];
  const buf = readFileSync(arq);
  const src = new Float32Array(buf.buffer, buf.byteOffset, buf.byteLength / 4);
  mkdirSync(pasta, { recursive: true });
  for (const c of CASOS) {
    const fn = warpFast(c.warp), o = [0, 0], out = new Float32Array(n * n);
    for (let y = 0; y < n; y++) {
      const ny = (y / n) * 2 - 1;   // mesma convencao do warpPass (envelope = canvas inteiro, startX = startY = 0)
      for (let x = 0; x < n; x++) {
        fn((x / n) * 2 - 1, ny, o);
        const sx = ((o[0] + 1) / 2) * n, sy = ((o[1] + 1) / 2) * n;
        if (!(sx >= 0 && sx <= n - 1 && sy >= 0 && sy <= n - 1)) continue;
        const x1 = Math.floor(sx), y1 = Math.floor(sy), fx = sx - x1, fy = sy - y1;
        const x2 = Math.min(x1 + 1, n - 1), y2 = Math.min(y1 + 1, n - 1);
        out[y * n + x] = (src[y1 * n + x1] * (1 - fx) + src[y1 * n + x2] * fx) * (1 - fy) + (src[y2 * n + x1] * (1 - fx) + src[y2 * n + x2] * fx) * fy;
      }
    }
    writeFileSync(resolve(pasta, c.nome + '.f32'), Buffer.from(out.buffer));
  }
  console.log('imagens:', CASOS.length, 'N=' + n, '->', pasta);
} else {
  const arredonda = (x) => Math.round(x * 1e9) / 1e9;
  const casos = CASOS.map((c) => {
    const fn = warpFast(c.warp), o = [0, 0];
    const grade = [];
    for (let j = 0; j < N_GRADE; j++) for (let i = 0; i < N_GRADE; i++) {
      const px = -LIM_GRADE + (2 * LIM_GRADE * i) / (N_GRADE - 1), py = -LIM_GRADE + (2 * LIM_GRADE * j) / (N_GRADE - 1);
      fn(px, py, o); grade.push([arredonda(px), arredonda(py), arredonda(o[0]), arredonda(o[1])]);
    }
    const sx = [], sy = [];
    for (let j = 0; j < N_CENTROS; j++) for (let i = 0; i < N_CENTROS; i++) {
      fn(((i + 0.5) / N_CENTROS) * 2 - 1, ((j + 0.5) / N_CENTROS) * 2 - 1, o); sx.push(arredonda(o[0])); sy.push(arredonda(o[1]));
    }
    return { nome: c.nome, warp: c.warp, grade, centros: { n: N_CENTROS, ordem: 'linha-major, linha 0 = topo (y=-1)', sx, sy } };
  });
  const sha = createHash('sha1').update(readFileSync(WARP)).digest('hex');
  const saida = resolve(opt('--saida', resolve(AQUI, 'exemplos_spec/warp_fixture_fxlab.json')));
  const j = { schema: 'visualizer.warp_fixture.v1', origem: 'labs/fx-lab/core/warp.mjs (warpFast)', warp_sha1: sha, convencao: 'normalizado [-1,1], eixos de tela (y para baixo), inverse mapping: (px,py) destino -> (sx,sy) origem',
    grade: { n: N_GRADE, lim: LIM_GRADE, formato: '[px,py,sx,sy]' }, casos };
  writeFileSync(saida, JSON.stringify(j));
  console.log('fixture:', saida, 'casos=' + casos.length, 'sha1=' + sha.slice(0, 10));
}
