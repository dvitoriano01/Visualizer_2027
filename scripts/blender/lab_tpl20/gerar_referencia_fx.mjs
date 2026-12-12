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
const { resolveFrame, normalizeRecipe } = await import(pathToFileURL(resolve(core, 'recipe.mjs')).href);
const sha1 = (f) => createHash('sha1').update(readFileSync(resolve(core, f))).digest('hex');
const cj = JSON.parse(readFileSync(casosPath, 'utf8'));
const N = cj.N;
const src = new Uint8ClampedArray(readFileSync(cj.bitmap));
if (src.length !== N * N * 4) throw new Error('bitmap com tamanho errado');
mkdirSync(saida, { recursive: true });
const manifesto = { nucleo: { 'cpu-pipeline.mjs': sha1('cpu-pipeline.mjs'), 'warp.mjs': sha1('warp.mjs'), 'recipe.mjs': sha1('recipe.mjs') }, N, arquivos: [] };
for (const c of cj.casos) {
  const receita = normalizeRecipe(c.receita);
  c.ts.forEach((t, k) => {
    const layout = { cx: N / 2, cy: N / 2, envW: N, envH: N };           // envelope = canvas inteiro (mesma convencao do warp no Blender)
    const frame = resolveFrame(receita, t, N, N, layout, 0);
    const out = renderCPU(src, frame);
    const f = `${saida}/${c.nome}_${k}.rgba`;
    writeFileSync(f, Buffer.from(out.buffer, out.byteOffset, out.byteLength));
    manifesto.arquivos.push({ nome: c.nome, k, t, arquivo: f });
  });
}
writeFileSync(`${saida}/referencia_manifesto.json`, JSON.stringify(manifesto, null, 1));
console.log('REF_OK', manifesto.arquivos.length, JSON.stringify(manifesto.nucleo));
