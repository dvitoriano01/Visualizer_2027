# Packs do usuário — seleção do que é realmente útil (2026-12-05)

Acesso: `E:\Banco de Samples\Vandalism` e `E:\Banco de Samples\Vengeance` **somente leitura** (nenhuma outra pasta do E:); `reference\Audio Reference\Samples` livre. Ver CLAUDE.md.
**Não copiar os packs.** Os scripts leem direto do E: (só os caminhos desta lista) e gravam o gabarito/mixagens em `lab/` (local, fora do Git). Samples de terceiros nunca no Git.
Regra anti-dispersão: **só entra o que está nesta lista.** Ampliar = editar esta lista com o motivo (qual detector e qual métrica destrava).

## Nível 1 — o ouro: construction kits (mix completa + partes separadas + MIDI, do próprio produtor)
Dão gabarito INDEPENDENTE em música real: a mix L/R é a entrada; as partes (kick, clap, bass, lead…) e os MIDIs são a verdade por instrumento. Destrava kick, caixa/clap, fills, baixo (notas), leads e estrutura de uma vez.
| Pasta | Conteúdo | Uso |
|---|---|---|
| `Vengeance\Vengeance - Dance Explosion Vol 1` (9 kits, 128–140 BPM, tom no nome) | `Complete Mix.wav` + Bassline / Drums & Perc (Kick, Clap Loop, Crash, Drum Mix) / Melody & Synth / Vocals / FX + MIDI | GT2-A: kick/clap/crash, baixo e leads por MIDI, voz |
| `Vandalism\Vandalism Shocking Construction Kits 1 (WAV, MIDI)` (10 kits, 126–134 BPM) | `FULL MIX.wav` + Bass / Lead / Pluck / Synth / Moog / Fill / Loop + MIDI | GT2-A: baixo/leads (MIDI), fills |
| `Vandalism\Vandalism.Shocking.Construction.Kits.3.SCD-DISCOVER` (6 kits) | idem (56 wav, 21 mid) | GT2-A (reserva/teste) |

## Nível 2 — viradas, fills e build-ups (camada 2 do SNARE2 e estrutura)
| Pasta | Uso |
|---|---|
| `Vengeance\Vengeance Ultimate Fills Vol 1` (House&Electro 128, HandsUp&Trance 140, Snares&FX Pairs, **MIDI Fills**) | fills com MIDI = rótulo exato de virada/roll; inserir sobre os kits do Nível 1 |
| `Vengeance\Vengeance Ultimate Fills Vol 2` (430 wav, 126 mid) | idem, mais variedade (teste) |
| `Vengeance\Vengeance Essential House Vol1\VEH1 Fills 128 BPM` | fills house (validação) |
| `Vandalism\Vandalism.Shocking.Build.Up.Effects.SCD-DISCOVER` (100 loops) | build-ups (rótulo de seção: build-up → drop) |
| `Vengeance\Vengeance Effects Vol. 3\VFX3 128 BPM Uplifter 4 Bars` e `... 8 Bars` | risers de build-up com duração exata |
- **Fora:** `Vengeance.Ultimate.Fills.Vol.1` (pasta DUPLICADA de Vol 1, mesmas contagens); Ultimate Fills Vol 3 (sem MIDI).

## Nível 3 — timbres reais de bateria (substituem os kits sintéticos do GT1), no máximo ~20 por classe
| Pasta | Classe |
|---|---|
| `Vengeance\Vengeance Essential House Vol1\VEH1 Kicks`, `...Vol2\VEH2 Kicks`, `...House 4\VEH4 Kicks` e `VEH4 Kicks Low` | kick |
| `reference\Audio Reference\Samples\808` e `Trap and 808 Kicks` (local) | kick_808 |
| `VEH1 Snares und Claps`, `VEH2 Snares`, `VEH2 Claps`, `VEH4 Snare`, `VEH4 Claps`, `VEH4 Shifted Claps & Snares` | snare / clap |
| `VEH1 Cymbals`, `VEH2 Cymbals`, `VEH4 Cymbals` | hat closed/open, crash |
| `reference\Audio Reference\Samples\CHT_FULL_DRUM_LPS`, `CHT_BASS_LPS` (local) | loops (validação de escuta, sem gabarito exato) |

## Fora do estudo (por ora)
Effects Vol 1/2 (atmos, lazers, noizes), Rhythm Guitars, Trance Sensation, Electro Essentials, Essential Clubsounds, Total Dance Sounds, Sound Electroshock, Minimal House, Future House, synths/basses soltos. Redundantes para o objetivo atual; só entram com motivo registrado.

## Plano de uso (próxima janela, 1 agente Opus)
1. **GT2-A** (kits do Nível 1): ler o MIDI e as partes para tirar a verdade por instrumento. Kick/clap pelo onset da parte isolada (sinal limpo, sem mistura), baixo/leads pelas notas do MIDI, BPM e tom pelo nome da pasta. A entrada do analisador é a `Complete/FULL MIX`.
2. **GT2-B**: mixagens novas = partes do kit + fills/build-ups do Nível 2 em posições conhecidas → rótulo exato de virada e build-up.
3. **GT1 v2**: trocar os kits sintéticos pelos timbres do Nível 3.
4. Rodar de novo kick2 / snare2 (camadas 1 e 2) / hat2 e o tuned4 contra o GT2. Divisão por KIT (treino / validação / teste), olhando o teste uma vez (ISSUE-2026-12-05-02).
5. Escuta do usuário em 3 kits antes de qualquer integração.
