# PROPOSTA: `3dv.render_spec.v0.3` — letra sincronizada (`textos[]`)

Frente C, 2026-12-12. **EXPERIMENT**, implementada no motor; `contracts/` não foi tocado (é da sessão principal). Schema: `render_spec.v0.3.proposta.schema.json` (gerado a partir do v0.2; o `$ref` da receita é relativo a `contracts/`). Exemplo: `scripts/blender/lab_tpl20/exemplos_spec/lyric_video_teste.json`.

## O que muda
v0.3 = v0.2 + um campo. Nada do v0.2 muda de sentido; spec v0.2 segue igual.

```json
"schema": "3dv.render_spec.v0.3",
"texto":  { "receita": {...}, "fonte": {...}, "layout": {...}, "reacao": {...} },
"textos": [
  { "valor": "LUZES NA\nAVENIDA", "de_s": 43.37, "ate_s": 45.23, "entrada_s": 0.1, "saida_s": 0.1 }
]
```

| Regra | Por quê |
|---|---|
| `texto` é o **estilo** de todas as linhas; `receita.text.value` é ignorado | uma receita só, sem repetir por linha |
| `de_s`/`ate_s` em **segundos do áudio**, não do clipe | o artista marca tocando a música; o mesmo `textos[]` serve para a prévia de 10 s e o vídeo final |
| `texto.janela_s` não é permitido junto de `textos` | dois relógios diferentes (clipe × áudio) |
| 1 a 200 linhas; uma por vez (sem sobreposição; coladas podem); duas fileiras = `\n` | um bloco na tela por vez |
| Entrada e saída por fade curto (padrão 0,1 s); já aparece no quadro da batida | sem efeito "caricato" |
| Todas as linhas usam o **mesmo corpo de letra**: a mais larga ocupa `largura_rel` (calculado sobre todas, também as fora da janela) | prévia e final iguais; uma linha longa demais encolhe todas |
| `receita.bolts` é recusado com `textos` | efeito reprovado; não vale o trabalho |
| Erros: saída 2 `E_SPEC`, como no v0.2 | |

## Resultado
Continua `3dv.render_result.v0.2`. Em `texto` entram `linhas_total` e `linhas[] = {indice, valor, quadro_ini, quadro_fim}` (só as que aparecem no clipe, quadros 1-based).

## O que o editor precisa garantir
- Quebrar linhas longas (sugestão: até ~14 caracteres por fileira em 9:16).
- Não gravar Pixelate nem Raios na receita (reprovados).
- Enviar os tempos do toque sem arredondar para o quadro; o motor arredonda.

## Não coberto (decidir depois)
- Destaque palavra por palavra (karaokê) e várias linhas simultâneas na tela.
- Posição/estilo diferente por linha ou por seção.
- `preview_stills`: mostra a linha do instante de cada estado; pode não haver nenhuma.
