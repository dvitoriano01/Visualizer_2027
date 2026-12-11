#!/usr/bin/env bash
# Miniaturas de catalogo: preview_stills (6 estados) de cada template em 9:16 pelo rodar_job.py (EEVEE rascunho). Sequencial (GPU unica).
# uso: bash rodar_catalogo.sh [formato=9x16] [pct=50] [amostras=16]   saida: lab/jobs_teste/catalogo/<formato>/<id>/ + resumo.tsv
FMT=${1:-9x16}; PCT=${2:-50}; AM=${3:-16}
RAIZ=F:/Projetos_2/Visualizer_2027
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
AUDIO=$RAIZ/lab/jobs_teste/audio/too_sweet.mp3
OUT=/f/Projetos_2/Visualizer_2027/lab/jobs_teste/catalogo/$FMT; mkdir -p "$OUT"; printf "id\texit\ttotal_s\tbuild_s\trender_s\tper_frame_s\tcodigo\n" > "$OUT/resumo.tsv"
IDS=$(grep -oE "id='[a-z_0-9]+'" /f/Projetos_2/Visualizer_2027/scripts/blender/lab_tpl20/tpl_params.py | sed "s/id='//; s/'//"; echo ico_tunel)
for ID in $IDS; do
  D=$OUT/$ID; mkdir -p "$D"
  EXTRA=''; [ "$ID" = ico_tunel ] && EXTRA=',"janela":{"t0_s":41.23,"dur_s":15},"analise":{"schema":"3dv.audio_analysis.v0.2","path":"F:/Projetos_2/Visualizer_2027/lab/export/SWEET_DISPOSITION__AUDIO_TEST__EDIT.full.v02.json"}'
  AU=$AUDIO; [ "$ID" = ico_tunel ] && AU=$RAIZ/lab/jobs_teste/audio/sweet.wav
  echo "{\"schema\":\"3dv.render_spec.v0.1\",\"job_id\":\"cat_${ID}_$FMT\",\"kind\":\"preview_stills\",\"template\":{\"id\":\"$ID\"},\"formato\":\"$FMT\",\"fps\":30,\"resolucao_pct\":$PCT,\"amostras\":$AM,\"motor\":\"EEVEE\"$EXTRA,\"midia\":{\"audio\":\"$AU\"},\"saida\":{\"pasta\":\"$RAIZ/lab/jobs_teste/catalogo/$FMT/$ID/out\"}}" > "$D/spec.json"
  T=$(date +%s)
  "$B" -b --factory-startup --python /f/Projetos_2/Visualizer_2027/scripts/blender/lab_tpl20/rodar_job.py -- spec=$RAIZ/lab/jobs_teste/catalogo/$FMT/$ID/spec.json > "$D/log.txt" 2>&1
  EX=$?
  COD=$(grep -E "^ZERROR" "$D/log.txt" | head -1 | sed -E 's/.*"code":"([A-Z_]+)".*/\1/')
  R="$D/out/result.json"
  if [ -f "$R" ] && [ $EX -eq 0 ]; then
    LINHA=$(node -e "const t=JSON.parse(require(\"fs\").readFileSync(process.argv[1])).timings_s;console.log([t.build,t.render,t.per_frame_avg].join(\"\\t\"))" "$R")
  else LINHA="-\t-\t-"; fi
  printf "%s\t%d\t%d\t%b\t%s\n" "$ID" $EX $(( $(date +%s) - T )) "$LINHA" "$COD" >> "$OUT/resumo.tsv"
done
echo FIM >> "$OUT/resumo.tsv"
