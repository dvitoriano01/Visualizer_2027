#!/bin/bash
# ESTUDO foto x nivel (retomavel: quadros ja gravados nao sao refeitos). Roda do Git Bash:
#   bash scripts/blender/lab_estudo_foto/estudo_lote.sh
R=F:/Projetos_2/Visualizer_2027
B="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"
S=$R/scripts/blender
OUT=$R/lab/estudo
mkdir -p $OUT
filtro() { grep -E "^EST|^C5 fontes|^C3D FIM|Error:|Traceback" | grep -v HIPEW; }
declare -A FOTOS=(
  [carro]=pexels-cicero-barbosa-439687521-15381774.jpg
  [rua]=pexels-gije-16807912.jpg
  [lua]=pexels-mo-eid-1268975-9888656.jpg
  [galpao]=pexels-harsh-kushwaha-804217-2058752.jpg
)
TUNEL=$OUT/t1_toosweet.blend
[ -f $TUNEL ] || "$B" -b --factory-startup --python $S/lab_t1_tunel/build_t1.py -- $TUNEL toosweet 7.9 240 2>&1 | filtro
for tag in carro rua lua galpao; do
  foto=$R/assets/images/${FOTOS[$tag]}
  [ -f $R/lab/c5/c5_est_$tag.blend ] || "$B" -b --factory-startup --python $S/lab_c5_cubo_capa/build_c5.py -- iter=10 tag=est_$tag foto=$foto quadros=160 2>&1 | filtro
  for n in N1 N2 N3; do
    [ -f $OUT/${tag}_$n/render.json ] || "$B" -b $R/lab/c5/c5_est_$tag.blend --python $S/lab_estudo_foto/estudo_render.py -- $n $OUT/${tag}_$n 2>&1 | filtro
  done
  [ -f $OUT/tunel_$tag.blend ] || C3_SAVE=$OUT/tunel_$tag.blend "$B" -b $TUNEL --python $S/lab_estudo_foto/estudo_pre_tunel.py --python $S/lab_c1_cenario_img/c3_dentro.py -- 18 est_$tag $foto 160 2>&1 | filtro
  [ -f $OUT/${tag}_N4/render.json ] || "$B" -b $OUT/tunel_$tag.blend --python $S/lab_estudo_foto/estudo_render.py -- N4 $OUT/${tag}_N4 2>&1 | filtro
  echo "EST FOTO PRONTA $tag"
done
echo "EST LOTE FIM"
