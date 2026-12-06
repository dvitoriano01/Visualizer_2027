# HANDOFF — Frente GT2: verdade INDEPENDENTE dos packs do usuário (construction kits + fills/build-ups + one-shots reais) — 2026-12-06

Status: **EXPERIMENT** (só medição; nenhum detector ajustado; nada integrado ao export/padrão). Regras lidas antes: CLAUDE.md (META E LIMITE),
SECURITY, PACKS_SELECAO, HANDOFF GT1, PLACAR, ISSUE-2026-12-04-02, ISSUE-2026-12-05-02, memória `snare-regra-4x4`.
Packs lidos direto do E: (só `Vandalism` e `Vengeance`, SOMENTE LEITURA; `gt2_common.check_path` recusa outro caminho do E:). Nada copiado/alterado lá.
Áudio gerado só em `lab/gt2/` (fora do Git, 636 MB; F: 16 GB livres). No Git: scripts `gt2_*.py` e JSONs pequenos (`assets/audio/gt2/`, 1,5 MB).

## 1. O que foi lido dos packs (inventário: `assets/audio/gt2/inventario_resumo.json`)
- **Nível 1 — 25 construction kits** (408 arquivos no Dance Explosion): Vengeance Dance Explosion Vol 1 = 9 kits (128–140 BPM, tom e modo no nome;
  Complete Mix 65–103 s; partes em loops de 0,25–16 compassos; 7–11 MIDI por kit; 6 kits com voz isolada); Vandalism Shocking CK 1 = 10 kits
  (126–134 BPM, só tônica no nome, FULL MIX + demo ~45 s, 2–6 MIDI); Shocking CK 3 = 6 kits (128 BPM, MIX ~46 s, 2–5 MIDI). Dr. Rude sem mix e sem MIDI.
- **IMPORTANTE (muda o plano original):** as partes NÃO são stems alinhados da Complete Mix; são LOOPS (1–16 compassos) do mesmo projeto.
  Por isso o GT2 é feito **remontando** os loops do produtor em arranjos conhecidos (verdade por construção); a Complete Mix do produtor serve
  para BPM/tonalidade (verdade do nome).
- Bateria isolada por kit: Vengeance tem `Kick 4_4` + `Kick` one-shot (9/9), `Kick Soft` (Hold Me), `Clap Loop` (Frontline), `Snare` (Hold Me,
  Dr. Rude), `Snarefill/SnareRoller/Roll Snare` (5 kits), loops de percussão `Loop 0x` (tops, misturam hat/clap/perc). Vandalism só tem loops
  de bateria inteiros (`Loop_Full`/`Loop`) + Claps/Snares/Hats soltos em poucos kits — **sem kick isolado**.
- **Nível 2:** VUF1 MIDI Fills = 45 .mid; **44 pares SNARE wav + MIDI** do produtor (Snares&FX Pairs 140 BPM, 1–16 compassos; 1 .MID inválido
  como SMF); Build Up Effects (Upfilters 4/8 compassos).
- **Nível 3:** VEH1/VEH2/VEH4 one-shots (clap, caixa, hat fechado/aberto, crash), ~20 por classe e **um pack por conjunto** (VEH1 treino,
  VEH2 validação, VEH4 teste).

## 2. Formato do gabarito (`assets/audio/gt2/<id>.json`, 50 arquivos + `manifest.json`)
Arranjo de 40 compassos no BPM do kit: **intro 8 | groove 8 (virada nos 2 últimos) | breakdown 8 | build-up 8 | drop 8**; variantes A
(bateria 0 dB, tops do kit) e B (bateria −6 dB, hats em semicolcheia, riser Vandalism no build-up). Master: normalização + saturação tanh.
- `rotulos`: `kick` (Vengeance: onsets da parte `Kick 4_4` isolada; Vandalism: onsets do grave < 150 Hz do loop de bateria, **aceito só se
  100% na batida e 3,5–4,5/compasso**: 6 kits válidos, os outros 10 viram `kick_nv` = neutro), `kick_soft` (Hold Me A), `clap`/`snare_backbeat`
  (one-shot VEH programado no 2/4 ou parte isolada do kit), `hat_closed`/`hat_open` (VEH programados), `snare_fill` (virada) e `snare_roll`
  (build-up) **das notas MIDI do produtor** (vel < 40 → `ghost`), neutros `perc_top`, `crash`, `kick_nv`.
- `notas.bass` / `notas.lead`: notas MIDI do kit **validadas contra a parte** (fração de notas com onset na parte a 40 ms + correlação de
  chroma; aceita se escore ≥ 0,55; atraso MIDI→áudio estimado e aplicado, 0–70 ms). Baixo com notas válidas em 21/50 mixes; leads em 45/50.
- `secoes`, `downbeats_s`, `beats_s` (exatos), `bpm`, `key` (do nome), `fontes` (de onde veio cada verdade).
- Atividade por grupo (baixo, leads, voz, bateria, fx) = RMS da parte isolada colocada, 100 qps: `lab/gt2/mix/<id>_act.npz` (local).
- Convenção de tempo = GT1 (início físico do evento). Divisão FIXA por kit: treino 13 kits / validação 5 / teste 7 (`gt2_build.SPLIT`).

## 3. Placar GT2 (F1 ±50 ms; dev = treino+validação, 36 mixes; TESTE 14 mixes lido UMA vez; `assets/audio/gt2/placar_gt2.json`)
| canal | dev | teste | comparação |
|---|---|---|---|
| **kick** kick2 (EXPERIMENT) | **0,929** (P 0,97 / R 0,89) | **0,908** (0,97 / 0,85) | tuned4 0,393 / 0,431 (P 0,27–0,29: o baixo vira kick, igual ao GT1) |
| kick2 por variante | A (0 dB) 0,969 · B (−6 dB) 0,886 | — | GT1 teste 0,603 (GMD/trap/808 e −12 dB são mais difíceis) |
| **rolls do build-up** snare2 (todos os rótulos) | **0,699** (0,77 / 0,64) | **0,734** | tuned4 0,088 / 0,113 (não vê rolls) |
| fills+rolls snare2 camada 2 (Vengeance) | 0,618 (0,81 / 0,50) | 0,712 | tuned4 0,089 / 0,032 |
| caixa backbeat (snare2 c1 / tuned4) | 0,374 / 0,344 | 0,239 / 0,278 | **RÉGUA INVÁLIDA**: ver §4 |
| hat (hat2 / tuned4) | 0,598 / 0,455 | 0,750 / 0,632 | idem (nível dos hats programados) |
| **BPM** (mixes GT2) | 36/36 certos | 14/14 | sem ×2/÷2 em 126–140 BPM |
| **BPM** (Complete Mix do produtor, 24) | 15/17 | 6/7 | 3 erros = **×4/3** (126→166, 128→171, 128→168; Ibiza, Revolution, 03) |
| fase da batida (mixes GT2) | 25 em fase / **8 no contratempo** / 3 outra | 12 / 1 / 1 | batida no contratempo = tempo 1 errado por meia batida |
| tempo 1 (downbeat F, ±50 ms) | 0,473 | 0,479 | com batida em fase: tempo 1 certo em 20/25 (dev) |
| fronteiras de seção (`phrase_8`, ±1 compasso) | F 0,795 (P 0,67 / R 0,97) | 0,725 | recall alto, sobra fronteira a cada 8 compassos |
| build-up (snare2, início ±1 compasso) | 13/36 acertos, 62 falsos | 5/14, 38 falsos | igual ao GT1 (0,17): não usar |
| **tonalidade** (MIREX) | Vengeance 0,907 (12/14 exatos) · Vandalism só tônica 11/22 | 0,493 | produtor: dev 0,782 / teste 0,514 |
| **baixo notas** (onset) / (onset + classe de altura) | 0,425 / 0,369 (P 0,33 / R 0,58) | 0,286 / 0,236 | primeira medida independente de notas de baixo |
| baixo `bass_env` corr / AUC | 0,441 / 0,866 | 0,483 / 0,834 | stems≈Demucs davam 0,705 / 0,888 |
| leads `lead_env2` corr / AUC | **0,632 / 0,920** | 0,678 / 0,941 | stems≈Demucs 0,765 / 0,916 |
| leads chroma top-1 / top-3 (vs MIDI) | **0,690 / 0,890** | 0,771 / 0,973 | stems≈Demucs 0,577 / 0,861 |
| voz `vocal_env` corr / AUC (6 kits com voz) | 0,496 / 0,780 (n 8) | 0,667 / 0,844 (n 2) | stems≈Demucs 0,760 / 0,877; média 0,49 sem voz nenhuma (alarme falso alto) |
Erro de tempo mediano (dev / teste): kick2 +12,8 / +7,9 ms; tuned4 kick +18 / +24 ms; caixa e hat ≈ 0–5 ms; rolls −6 / −15 ms (verdade MIDI + atraso estimado; parte do desvio pode ser do alinhamento MIDI→áudio). Tudo dentro de 1 quadro a 30 fps, mas o kick do GT2 sai ~10 ms mais tarde que no GT1 (convenção de onset da parte isolada = 1ª amostra ≥ 10% do pico, mais tardia que os −40 dB do GT1).

## 4. Leitura honesta / o que muda nas prioridades
1. **KICK em EDM 4x4 real está RESOLVIDO no GT2 pelo kick2** (0,93 dev / 0,91 teste, P 0,97): acima da meta CANON 0,85, inclusive com a bateria
   a −6 dB (0,89). O tuned4 (padrão da exportação) continua 0,39–0,43 (o baixo vira kick). O gargalo do kick2 é o que o GT1 mostra (GMD, trap/808,
   −12 dB), não EDM 4x4. **Prioridade: escuta E2 + KICK8 em faixas reais, depois decidir integrar kick2.**
2. **Rolls/viradas:** snare2 camada 2 acha ~0,70 dos rufos reais do produtor (MIDI); tuned4 quase nada (0,09). O **build-up** como seção continua
   falho (13/36). Estudo dos 20 rolls de 8 compassos (`estudo_rolls.json`): densidade mediana 9→7→8→11→13→12→16→**24,5** notas/compasso e
   velocidade 88→117 (crescendo); a densidade do ÚLTIMO compasso é ~2× a do primeiro — molde direto para um detector de build-up por densidade +
   crescendo (em vez do limiar de 2 parâmetros que sobreajustou no SNARE2).
3. **Caixa backbeat e hat no GT2 = RÉGUA INVÁLIDA nesta versão:** os one-shots VEH programados ficaram baixos demais perante os tops reais do kit
   (checagem: subida 1–5 kHz no clap da verdade só +3 dB em You & Me A, contra +7 dB no hat do contratempo; com o Clap Loop do próprio kit,
   Frontline A, +14 dB e snare2 c1 0,84). Não tirar conclusão de caixa/hat destes números. Correção (GT2 v1.1): nível do clap/hat programado casado
   com o `Drum Mix 16Bars` do próprio kit (energia 1–5 kHz no 2/4), e rodar caixa/hat de novo (2ª leitura do teste só para essas linhas, declarada).
4. **BPM: o ×2/÷2 NÃO apareceu em 126–140 BPM** (50/50 GT2, 21/24 produtor). O erro novo é **×4/3** (3 mixes do produtor, ~166–171 BPM) e
   **fase no contratempo** (8/36 mixes; house com hat/baixo no contratempo): a batida cai meia batida fora e o tempo 1 vai junto. Isso é mais
   grave para a animação que o ×2 (cada pulso fica no lugar errado). **Prioridade alta nova: fase da batida em 4x4 (o kick2 já acha o kick com
   P 0,97 → ancorar a fase no kick).**
5. **Tonalidade:** ótima quando o kit é Vengeance (12/14 exatos); fraca nos Vandalism (tônica só 11/22; erros = quinta/relativo, o placar sem
   modo não dá meio ponto). Produtor: 0,78 dev.
6. **Baixo notas** (primeira medida independente): onset F1 0,43, com classe de altura 0,37 — longe do "0,844 por batida" medido no stem.
   A métrica por nota é mais dura que classe por batida; o recall (0,58) é razoável e a precisão (0,33) é o problema (notas extras: kick/sidechain).
   `bass_env` corr cai de 0,70 (stem) para 0,44 aqui (AUC 0,87 mantida): a curva liga/desliga certo, mas a forma (sidechain/pump real) não segue.
7. **Leads** estão melhor que o medido em stems (chroma top-1 0,69–0,77 vs MIDI). **Voz:** curva dispara sem voz (média 0,49 em mixes SEM voz) —
   falso positivo alto para leads/pads; só 6 kits têm voz, n pequeno.

## 5. Comparação com o GT1
| | GT1 teste (sintético + GMD + acomp. real) | GT2 teste (partes reais de EDM) |
|---|---|---|
| kick2 | 0,603 | 0,908 |
| tuned4 kick | 0,380 | 0,431 |
| snare2 rolls/fills | 0,670 | 0,71–0,73 |
| snare2 backbeat | 0,738 | (régua inválida) |
| hat2 | 0,888 | (régua inválida) |
| build-up snare2 | F 0,17 | 5/14 |
Os dois concordam: kick2 ≫ tuned4; rolls só com snare2; build-up falho. O GT2 mostra que o GT1 é mais difícil que EDM 4x4 real no kick.

## 6. Escutas geradas (formato so1; `lab/gt2/escuta/`, chave em `info.json`) — registradas em `ESCUTAS_SEGUNDA.md` item E2
Kits: You & Me (Vengeance, validação), Palma De Mallorca (Vandalism CK1, treino, kick derivado), 03 (CK3, treino, kick derivado).
- `<kit>_kick_verdade.wav` (compassos 8–16): bip 2,5 kHz em cada kick DA VERDADE → **ok / sobra / falta** (valida o gabarito, sobretudo o
  kick derivado dos Vandalism).
- `<kit>_rufo_A.wav` e `_rufo_B.wav` (compassos 22–33): bip 3,5 kHz no rufo; um é a verdade MIDI, o outro o snare2 (ordem sorteada) →
  **A / B / C (iguais)** "qual acompanha o rufo".
- `<kit>_so1.wav` (compassos 20–36): bip 2,5 kHz só no tempo 1 DETECTADO → **ok / adiantado / atrasado / fora**. Pela verdade: You & Me
  −219 ms e 03 +235 ms (= meia batida: batida no contratempo), Palma 0 ms.

## 7. Outros estudos que estes dados permitem (propostos, não feitos)
1. **Build-up por densidade + crescendo** com o molde dos 43 rolls MIDI (§4.2); dá rótulo exato de início/fim.
2. **Fase da batida ancorada no kick** (kick2) — testar nas 50 mixes GT2 (verdade exata de batida/tempo 1) e no GT1.
3. **Transcrição de baixo contra MIDI**: 21 mixes com notas validadas; medir oitava (o MIDI às vezes está transposto em relação ao som).
4. **Perfis de timbre por pacote/gênero** (kicks VEH1/2/4, kicks dos 9 kits): centroide, decaimento, queda de altura → prior do kick2/kick_soft.
5. **Curvas de energia por parte**: atividade exata por grupo em cada seção → regra de "seção" (breakdown = sem kick; drop = kick + crash) para
   estrutura.
6. **Sidechain real**: o baixo dos kits vem com pump do produtor → medir a profundidade/release típica (curva de bombeamento para animação).
7. **BPM ×4/3**: as 3 mixes do produtor que falham são o caso de teste da regra de oitava.
8. **GT1 v2** (Nível 3 no GT1): NÃO feito. Os nomes VEH não batem com os prefixos de `gt1_kits.PACK_NAMES`; caminho seguro: subclasse de
   `SampleKit` com mapa por regex (`Hard Kick`, `Snares & Claps`, `Hihat Closed/Open`, `Crash`) num script `gt2_gt1v2.py` e `--tag _veh` com
   manifesto separado (cuidado: o `gt1_render` grava `assets/audio/gt1/manifest.json`; checar `--tag` antes de rodar). VEH já está no GT2.

## 8. Como rodar
```
blender -b --factory-startup --python scripts/audio/gt2_scan.py            # inventário (E: só leitura)
blender -b --factory-startup --python scripts/audio/gt2_build.py -- [--only teste] [--kit filtro]   # 50 mixes, ~2 min
blender -b --factory-startup --python scripts/audio/gt2_pred.py -- tudo     # exportação tuned4 + kick2/snare2/hat2 + mixes do produtor (~60 min)
blender -b --factory-startup --python scripts/audio/gt2_eval.py             # placar
blender -b --factory-startup --python scripts/audio/gt2_listen.py           # escutas
blender -b --factory-startup --python scripts/audio/gt2_rolls_study.py      # estudo dos rolls MIDI
```
`blender` = `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`. Módulos: `gt2_common.py` (WAV 16/24/32/float, MIDI com duração,
guarda de caminho), `gt2_truth.py` (onsets de parte isolada por envelope de pico, atividade, atraso MIDI→áudio), `gt2_probe.py` (diagnóstico).
**Reprodutibilidade:** `gt2_build` sorteia por CRC do nome do kit; mexer na lista de pares VUF muda os sorteios (o .MID inválido fica na lista
de propósito).

## 9. Pendências
1. Escuta E2 (9 arquivos) — antes de qualquer integração.
2. GT2 v1.1: nível dos one-shots programados casado com o Drum Mix do kit; refazer caixa/hat.
3. Fase da batida no contratempo (8/36) e BPM ×4/3 (3/24) → frente TEMPO com esta régua.
4. Placar de tonalidade com meio ponto para quinta quando o modo é desconhecido (Vandalism).
5. Nada foi integrado; analyser/* intocado; tuned*.json intocados.
