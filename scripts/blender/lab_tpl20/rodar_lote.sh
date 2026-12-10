#!/usr/bin/env bash
# TPL20 - LOTE HEADLESS (prova para o SaaS): anima cada template do catalogo com a analise de um audio e renderiza quadros.
# uso: bash rodar_lote.sh <slug de lab/export> <t0> <seg> [formato=16x9] [ids separados por virgula | todos]
# saida: lab/tpl20/lote/<slug>/<id>_<quadro>.png + resumo.txt (OK/FALHA e tempo por template). Nada vai ao Git.
SLUG=${1:-REEL_GPR001}; T0=${2:-20}; SEG=${3:-4}; FMT=${4:-16x9}; IDS=${5:-todos}
RAIZ=F:/Projetos_2/Visualizer_2027
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
SAIDA=$RAIZ/lab/tpl20/lote/$SLUG; mkdir -p "$SAIDA"; : > "$SAIDA/resumo.txt"
if [ "$IDS" = "todos" ]; then
  IDS=$(grep -oE "id='[a-z_0-9]+'" "$RAIZ/scripts/blender/lab_tpl20/tpl_params.py" | sed "s/id='//; s/'//" | paste -sd, -)
fi
NF=$(( SEG * 30 ))
for ID in ${IDS//,/ }; do
  T=$(date +%s)
  "$B" -b --factory-startup --python $RAIZ/scripts/blender/lab_tpl20/tpl_animar.py -- id=$ID slug=$SLUG t0=$T0 seg=$SEG formato=$FMT \
     png=$SAIDA/$ID.png quadros=8,$((NF/2)),$((NF-4)) pct=25 amostras=16 > "$SAIDA/$ID.log" 2>&1
  N=$(ls "$SAIDA"/${ID}_*.png 2>/dev/null | wc -l)
  if [ "$N" -ge 3 ]; then R=OK; else R=FALHA; fi
  echo "$ID $R quadros=$N $(( $(date +%s) - T ))s" >> "$SAIDA/resumo.txt"
done
echo FIM >> "$SAIDA/resumo.txt"
