#!/bin/bash
# Roda a receita automatica em varias fotos: tipo de cena, planos, modo (paralaxe ou fiel) e um quadro do drop.
#   bash scripts/blender/lab_estudo_foto/estudo_receitas.sh
R=F:/Projetos_2/Visualizer_2027
B="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"
I=$R/assets/images
n=0
for f in $(ls $I | grep -iE "\.(jpg|jpeg|png)$" | awk 'NR % 2 == 1' | head -14); do
  n=$((n + 1)); tag=m$(printf "%02d" $n)
  echo "FOTO $tag ${f:0:40}"
  "$B" -b --factory-startup --python $R/scripts/blender/lab_c5_cubo_capa/build_c5.py -- iter=${ITER:-21} tag=$tag foto=$I/$f quadros=180 pct=30 spp=12 2>&1 \
    | grep -E "^C5 receita|^C5 porta|^C5 assunto|^C5 luz|Traceback|Error:" | grep -vE "HIPEW|Not freed"
done
echo "RECEITAS FIM"
