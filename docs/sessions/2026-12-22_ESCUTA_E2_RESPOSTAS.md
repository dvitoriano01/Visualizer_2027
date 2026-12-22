# Escuta E2: respostas do dono (22/12/2026)
Áudios em `lab/gt2/escuta/` (itens E2a a E2c de `ESCUTAS_SEGUNDA.md`). Medições refeitas em 22/12 com `lab/gt2/pred`.

| Música | Bumbo do gabarito (E2a) | Rufo: escolheu (E2b) | O que era | Tempo 1 (E2c) |
|---|---|---|---|---|
| You & Me | ok | B, "OK perfeito" | gabarito MIDI | ok |
| Palma | ok | A, "OK perfeito" | gabarito MIDI | ok |
| 03 | ok | B, "OK" | gabarito MIDI | atrasado |

No rufo ele só respondeu o que estava ok; a leitura "o outro não estava" é da sessão.

**Conclusões**
1. **Gabarito do bumbo validado** nas três, inclusive o derivado dos Vandalism.
2. **`snare2` não foi o escolhido em nenhuma: não integrar por ora.** No trecho do rufo, o gabarito tem 68, 72 e 88 toques; o detector marcou 37, 136 e 68 e ficou a menos de 50 ms de 23, 69 e 72 toques do gabarito (um bip pode cobrir dois toques próximos).
3. **Tempo 1:** a "03" está cerca de 235 ms (meia batida) atrasada em todo o trecho ouvido, e o ouvido confirma. A "You & Me" está cerca de 220 ms adiantada até perto do drop e acerta dali em diante; ele respondeu ok.
4. **`capa_lib.confere_grade` não corrige a "03"** (testado em 22/12: nenhuma correção aplicada nas três). Caminho sugerido no GT2 §5, item 4: prender a fase ao bumbo com o `kick2`.
