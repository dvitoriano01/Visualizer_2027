// Referencia dos efeitos do FX Lab (Zentraw_2027/labs/fx-lab/core, SOMENTE LEITURA) para a paridade do texto no Blender.
//   node gerar_referencia_fx.mjs <casos.json> <pasta_saida> [--core <pasta/core>]
// casos.json: { N, bitmap: "<RGBA8 cru NxNx4, NAO pre-multiplicado, topo primeiro>", casos: [ { nome, receita (parcial), ts: [t...] } ] }
// Para cada caso e t: resolveFrame(receita, t, N, N, layout=canvas inteiro) + renderCPU -> <pasta>/<nome>_<k>.rgba (RGBA8 NAO pre-multiplicado, topo primeiro).
// Escreve tambem referencia_manifesto.json com o sha1 dos arquivos do nucleo usados (o que foi comparado).
import { pathToFileURL } from 'node:url';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { resolve } from 'node:path';

const argv = process.argv.slice(2);
const opt = (n, p) => { const i = argv.indexOf(n); return i >= 0 ? argv[i + 1] : p; };
const core = resolve(opt('--core', 'F:/Projetos_2/Zentraw_2027/labs/fx-lab/core'));
const [casosPath, saida] = argv.filter((a, i) => !a.startsWith('--') && argv[i - 1] !== '--core');
const { renderCPU } = await import(pathToFileURL(resolve(core, 'cpu-pipeline.mjs')).href);
const { resolveFrame, normalizeRecipe, boltPath } = await import(pathToFileURL(resolve(core, 'recipe.mjs')).href);
const sha1 = (f) => createHash('sha1').update(readFileSync(resolve(core, f))).digest('hex');
const cj = JSON.parse(readFileSync(casosPath, 'utf8'));
const N = cj.N;
const src = new Uint8ClampedArray(readFileSync(cj.bitmap));
if (src.length !== N * N * 4) throw new Error('bitmap com tamanho errado');
mkdirSync(saida, { recursive: true });

// Raios: o FX Lab os desenha com o stroke do canvas 2D (src/ui.js drawText), que nao existe no Node. Aqui: MESMO boltPath do nucleo + rasterizacao por
// distancia (pontas/juncoes redondas, borda de 1 px) sobre o bitmap, como source-over em 8 bits: cor, depois nucleo branco com 35% da largura.
const hexRgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
function traco(img, pts, larg, cor) {
  const r = larg / 2, d = new Float32Array(N * N).fill(1e9);
  for (let s = 0; s + 1 < pts.length; s++) {
    const [x0, y0] = pts[s], [x1, y1] = pts[s + 1], dx = x1 - x0, dy = y1 - y0, l2 = dx * dx + dy * dy;
    for (let y = Math.max(0, Math.floor(Math.min(y0, y1) - r - 2)); y < Math.min(N, Math.ceil(Math.max(y0, y1) + r + 2)); y++) {
      for (let x = Math.max(0, Math.floor(Math.min(x0, x1) - r - 2)); x < Math.min(N, Math.ceil(Math.max(x0, x1) + r + 2)); x++) {
        const t = l2 > 0 ? Math.min(1, Math.max(0, ((x + 0.5 - x0) * dx + (y + 0.5 - y0) * dy) / l2)) : 0;
        const q = Math.hypot(x + 0.5 - (x0 + t * dx), y + 0.5 - (y0 + t * dy));
        if (q < d[y * N + x]) d[y * N + x] = q;
      }
    }
  }
  for (let i = 0; i < N * N; i++) {
    const c = Math.min(1, Math.max(0, r - d[i] + 0.5));
    if (!c) continue;
    const p = i * 4, a0 = img[p + 3] / 255, a = c + a0 * (1 - c);
    for (let k = 0; k < 3; k++) img[p + k] = (cor[k] * c + img[p + k] * a0 * (1 - c)) / a;
    img[p + 3] = a * 255;
  }
}
function comRaios(receita, t, geo) {
  if (!receita.bolts.on) return src;
  const img = new Uint8ClampedArray(src), b = receita.bolts, u = N / 1000, passo = Math.floor(t * b.rate);
  for (let i = 0; i < b.count; i++) {
    const pts = boltPath(receita.seed, passo, i, geo.cx, geo.cy, geo.tw, geo.th, b.intensity, u);
    const lw = (4 + b.intensity * 6) * u;
    traco(img, pts, lw, hexRgb(b.color)); traco(img, pts, lw * 0.35, [255, 255, 255]);
  }
  return img;
}
const manifesto = { nucleo: { 'cpu-pipeline.mjs': sha1('cpu-pipeline.mjs'), 'warp.mjs': sha1('warp.mjs'), 'recipe.mjs': sha1('recipe.mjs') }, N, arquivos: [] };
for (const c of cj.casos) {
  const receita = normalizeRecipe(c.receita);
  c.ts.forEach((t, k) => {
    const layout = { cx: N / 2, cy: N / 2, envW: N, envH: N };           // envelope = canvas inteiro (mesma convencao do warp no Blender)
    const frame = resolveFrame(receita, t, N, N, layout, 0);
    const out = renderCPU(comRaios(receita, t, cj.geo), frame);
    const f = `${saida}/${c.nome}_${k}.rgba`;
    writeFileSync(f, Buffer.from(out.buffer, out.byteOffset, out.byteLength));
    manifesto.arquivos.push({ nome: c.nome, k, t, arquivo: f });
  });
}
writeFileSync(`${saida}/referencia_manifesto.json`, JSON.stringify(manifesto, null, 1));
console.log('REF_OK', manifesto.arquivos.length, JSON.stringify(manifesto.nucleo));
