# Pedido do usuário sobre as 3 câmeras (2026-12-08 ~04h15 local) — VALE ATÉ CUMPRIDO
Continuação do handoff `2026-12-08_HANDOFF_sessao.md` §5d.
1. As cenas 16:9 estão **sem animação** (corrigir). Suspeito: `render_reel.py` renderizava cena que não era a ativa.
2. **NÃO tirar** os passos de desfoque das legendas: voltar `LENTE ciclo=('fundo','','frente','')`. Nas câmeras novas as
   legendas podem até desfocar, mas sem complicar: o fundo já fica levemente desfocado nelas, independentemente do kick 1.
3. Não precisa girar 180° completo (distorceria muito): **testar o limite aceitável** do giro.
4. O objeto deve ter **mais zoom** nas duas câmeras novas.
Obs.: a fila de vídeos das 3 câmeras (b2m0ajoti) foi parada para não renderizar com o defeito.
