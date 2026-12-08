# RECORRENTES (problemas que reaparecem) — criado 2026-12-05
| Problema | 1ª data | Ocorrências | Prioridade | Nota |
|---|---|---|---|---|
| Oitava do BPM (÷2/×2): Hey Ya, B-52's, dnb, trap, librosa | 2026-12-04 | 4 | Alta | Saída com alternativas; frente C |
| Gabarito circular/viesado (convenção de tempo, exclusão de coincidentes) | 2026-12-04 | 2 | Alta | ISSUE-2026-12-04-01/02; frente D |
| Kick vazando para bandas de snare/hat | 2026-12-04 | 3 | Média | competição assimétrica; só validar com gabarito independente |
| Disco cheio (C: 21 GB, F: ~6 GB) | 2026-12-05 | 1 | Média | medir antes de baixar |
| Pista de bateria contradiz harmonia no tempo 1 (Sweet: acento da bateria em 1/3) | 2026-12-05 | 2 | Média | pesar pistas pela separabilidade na faixa; base kick/snare errava 1×3 (frente A) |
| Modo frígio lido como maior (Candy Shop; Freaky era erro do RÓTULO) | 2026-12-05 | 1 | Baixa | rótulos do separador falham: usar key_verified (frente A) |
| Seções em faixas longas: poucas fronteiras | 2026-12-05 | 3 | Média | limiar global; usar adaptativo por janela (frente A) |

| Tempo 1 (fase do compasso) em faixas "inusitadas" (hip-hop de sample, remix, new wave) | 2026-12-04 | escutas 12-04 e 12-05 (Hey Ya, Falco, Turn the Lights, Psycho Killer, Shoop) | ALTA — próxima frente de alto nível |
| Gabaritos derivados de NMF/heurística inflados (kick v1, caixa v1 e v2, kick v2 em Sweet/Love) | 2026-12-05 | 4 escutas | ALTA — gabarito por escuta/anotação, não por heurística |
| **Ajustar bateria contra gabarito não independente** (ISSUE-2026-12-04-02 → repetido em 05/12: D1, QUAL1a, KICK3–6, SNARE1) | 2026-12-04 | 2 dias, ~8 frentes | MÁXIMA — ver ISSUE-2026-12-05-02; bloquear frentes de bateria sem gabarito E-GMD/escuta |
| Grade de batidas em Turn the Lights (deslize → deriva) | 2026-12-05 | 3 | RESOLVIDO 2026-12-05 (T1H, escuta do usuário OK) |
| **Foto do usuário parece papel de parede / fundo trocado** (C2, C3, C4, C5) | 2026-12-05 | 4 (12-05, 12-06, 12-07, 12-08) | MÁXIMA — frente atual; medir paralaxe, não só olhar |

- 2026-12-08: **render headless de cena não ativa sai parado** (16:9). Prevenção: `render_reel.py` ativa a cena; conferir
  quadros distantes de CADA formato antes de enviar. **Parar tarefa em segundo plano não encerra o laço .sh/Blender**:
  encerrar só os processos sem janela (nunca o Blender do usuário).
