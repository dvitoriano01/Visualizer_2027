# O QUE OUVIR / VER NA SEGUNDA-FEIRA (2026-12-08) — roteiro único
Criado em 2026-12-06 a pedido do usuário ("Documente tudo que eu preciso ouvir depois"). Atualizado a cada nova escuta gerada (inclusive as do GT2). Cada item diz: o arquivo, o que observar e o formato da resposta. Responder tudo numa linha no fim, ex.: `E1 ok · E2 sobra · V1 A · ...`.
Arquivos `lab/` e vídeos são LOCAIS (fora do Git). Caminhos relativos a `F:\Projetos_2\Visualizer_2027`.

## E — ESCUTAS DO ANALISADOR (fone; volume médio)
### E1 — Hat (chimbal) novo `hat2` (escuta10) — destrava a integração do hat
Arquivos: `lab/escuta10/sweet_hat2.wav` (Sweet 35–50 s), `lab/escuta10/mambo_hat2.wav` (Mambo 8–23 s), `lab/escuta10/candy_hat2.wav` (Candy 7,5–22,5 s). Música a −18 dB + **bip agudo (2,5 kHz) em cada hat detectado**.
O que observar: os bips caem nos chimbais? Sobram bips (onde não há hat)? Faltam (hats sem bip)?
Suspeitas do agente: Mambo talvez esteja PERDENDO hats (20 bips, ~0,5 por batida); Candy com POUCOS (5 bips).
Resposta por faixa: `ok` / `sobra` / `falta` / `fora do tempo`.

### E2 — GT2 (packs) — escutas de 3 kits (gerado 2026-12-06; detalhe em `2026-12-06_HANDOFF_frente_GT2.md` §6)
Pasta `lab\gt2\escuta\` (música −12 dB + bip). Kits: **VDX1_134BPM_** = You & Me (Vengeance), **128_C_Palma_** = Palma De Mallorca
(Vandalism), **03_A** = Shocking CK 3 nº 03. Tempos exatos de cada trecho em `lab\gt2\escuta\info.json`.
- **E2a — kick da VERDADE** (`VDX1_134BPM__kick_verdade.wav`, `128_C_Palma__kick_verdade.wav`, `03_A_kick_verdade.wav`; groove, compassos 8–16,
  ~15 s): bip agudo em cada kick do gabarito. Observar se cada bip cai num kick e se falta kick sem bip. Resposta por kit: `ok` / `sobra` / `falta`.
  (Em Palma e 03 o kick do gabarito foi derivado do grave do loop; esta escuta o valida.)
- **E2b — rufo do build-up** (`<kit>_rufo_A.wav` e `<kit>_rufo_B.wav`; compassos 22–33, ~20 s, do fim do breakdown ao início do drop): bip mais
  agudo (3,5 kHz). Um arquivo é a verdade MIDI do produtor, o outro é o detector snare2 (ordem sorteada, chave em `info.json`). Pergunta: qual
  acompanha melhor o rufo da caixa? Resposta por kit: `A` / `B` / `C` (iguais).
- **E2c — tempo 1 detectado** (`<kit>_so1.wav`; compassos 20–36, ~30 s): bip SÓ no tempo 1 que a exportação achou. Observar se cai no "UM"
  (entrada do drop = um "UM"). Resposta por kit: `ok` / `adiantado` / `atrasado` / `fora`. (A medida já indica meia batida fora em You & Me e 03.)
Exemplo de resposta: `E2a ok/ok/sobra · E2b A/B/C · E2c fora/ok/fora`.

## V — VÍDEOS DE VALIDAÇÃO DAS CURVAS (olho + ouvido)
### V1 — Curvas de voz, leads e baixo (vídeos VAL) — decide a promoção a CANON da "curva de atividade"
Arquivos: `renders/iterations/val_Sweet.mp4` (Sweet 40–60 s) e `renders/iterations/val_Love_Missile.mp4` (Love Missile 177–197 s). 20 s cada. Gráfico com 3 faixas, de cima para baixo: **VOZ (laranja)**, **LEADS (verde)**, **BAIXO (azul)**; cursor branco acompanha o som.
O que observar: cada curva SOBE quando o instrumento toca e DESCE quando para? Atraso visível?
Resposta por curva: `A` acompanha bem / `B` acompanha com atraso ou exagero / `C` não acompanha.

## C — CENA COM FOTO (C3) — vídeos de validação (já enviados ao celular)
### C1 — 3 vídeos de 10 s, músicas diferentes (animação, distorção, viabilidade)
Obs.: a estrada saiu ANTES das correções iter15 (borda/anel); corredor e caverna já com elas.
Arquivos: `renders/iterations/c3_iter15_estrada_heyya.mp4` (anel de energia, Hey Ya), `c3_iter15_corredor_sweet.mp4` (anel de energia, Sweet), `c3_iter15_caverna_mambo.mp4` (anel de rochas, Mambo — usa o T1 ANTIGO, reações anteriores ao ANIM1).
O que observar: (a) paredes/bordas distorcidas? (b) o elemento parece DENTRO da foto? (c) a reação à música convence? (d) algo "quebra" (faixa escura, esticão, buraco)?
Resposta por vídeo: `a ok/ruim · b sim/não · c sim/não · d <onde>`.
### C2 — iter17: câmera ENTRA na foto + anel ilumina (resposta ao feedback "parece tela de fundo")
Arquivo: `renders/iterations/c3_iter17_corredor_sweet.mp4` (comparar com `c3_iter15_corredor_sweet.mp4`).
O que observar: agora parece que a câmera anda DENTRO do corredor? Algo distorce ou "atravessa" a parede?
Resposta: `melhor` / `igual` / `pior` + onde.

## A — ANIMAÇÃO (ANIM1)
### A1 — Clarão de troca de seção (`section_flash` 0,5 → 0,3?)
Arquivo: `renders/iterations/anim1_heyya_1.mp4` (Hey Ya 34,7–44,7 s), por volta de **7 s** (quadro 210: troca de seção + tempo 1 + corte para plano próximo no mesmo instante).
O que observar: o brilho estoura demais nesse momento?
Resposta: `baixar` / `manter`.

## D — DECISÕES (sem áudio)
- D1 Formato compacto das curvas (o JSON da Blue Monday tem 6,1 MB): `npz` / `curvas decimadas` / `binário` / `tanto faz`.
- D2 Push dos commits locais (C3 iter05–15, CANON Depth Anything, pendências): `PUSH` / `depois`.
- D3 Qualidade cinemática do ANIM1: conversar antes de mexer (marcar um momento).

Lista completa de pendências (não só escutas): `docs/sessions/PENDENCIAS.md`.

## RESPOSTAS DO USUÁRIO (2026-12-07; segunda-feira é 07/12, não 08/12 como no título)
Chave do teste cego E2b: `lab/gt2/escuta/info.json`.
| Item | Resposta | Leitura |
|---|---|---|
| E1 | "Referências ruins para hats. Talvez sweet_hat2.wav esteja correto" | Hat2 NÃO validado; refazer a escuta com trechos de chimbal em destaque. |
| E2a | 3/3 OK | Verdade de kick do GT2 validada. |
| E2b VDX1 | A (= snare2) acompanhou mais o piano que a caixa; B (= MIDI) OK | Usuário preferiu a verdade nos 3 kits (teste cego). |
| E2b Palma | A (= MIDI) OK; B (= snare2) muitos cliques além da caixa | snare2 com falsos positivos. |
| E2b 03 | A (= snare2) faltaram poucos; B (= MIDI) OK, bem preciso | snare2 com poucas perdas. |
| E2c | VDX1 OK; Palma OK; 03 "OK"; 03 "No contratempo" (linha repetida) | A CONFIRMAR: medida do GT2 = VDX1 −219 ms, Palma 0 ms, 03 +235 ms (VDX1 e 03 meia batida fora). |
| V1 | Acompanha | Curva de atividade aprovada (CANON, GENERAL_GUIDE §6). |
| C2 | iter15 e iter17 bem iguais | iter17 não resolveu o "parece tela de fundo". |
| C1 | Não dá para perceber distorções: as fotos não têm bons parâmetros | Trocar as fotos de teste. |
| A1 | Está bom, só entra num momento errado | Manter `section_flash` 0,5; corrigir o INSTANTE (Hey Ya, ~7 s / quadro 210). |
| D1, D3 | sem resposta | abertas. |

### Complemento (2026-12-07)
- **E2c corrigido pelo usuário:** Palma OK; 03 no contratempo.
- **VDX1 medido no próprio arquivo** (bips de 2,5 kHz contra a grade da construção): bip em 0,49 da batida = CONTRATEMPO, como o 03 (Palma 0,98 = na batida). O usuário tinha marcado OK; para a frente FASE vale a verdade por construção.
- **A1:** o clarão deveria entrar no impacto do DROP, aos **9 s** do vídeo (43,7 s da música, quadro 270), e não aos 7 s.

## E3 — chimbal novo (2026-12-07, frente FINAL DO ESTUDO) — AGUARDA o usuário
Arquivos `lab/gt2v11/escuta/*_hat_A.wav` / `*_hat_B.wav` (3 kits, teste cego; chave em `info.json`). Qual acompanha melhor o chimbal? `A` / `B` / `C`. No kit Awake um dos arquivos não tem bip (o detector não achou nenhum).

### E3 — RESPOSTAS (2026-12-07; chave em `lab/gt2v11/escuta/info.json`)
| Kit | A | B | Leitura |
|---|---|---|---|
| Frontline | verdade: OK | hat2: ERRADO | hat2 falha neste kit (22 contra 32 chimbais). |
| You & Me | hat2: OK | verdade: OK | hat2 aprovado (38 contra 32; sobras não percebidas). |
| Awake | verdade: "não dá pra ouvir os hihats" | hat2: sem click (0) | Gabarito inaudível: não é prova de erro do detector. Tirar/neutralizar chimbal inaudível da régua e remedir. |
