#!/usr/bin/env bash
# Videos de 8 s (9:16, EEVEE rascunho) dos templates "bons" do triage, um por vez; espera a GPU (so o Blender do dono, PID 5744, e ignorado).
# uso: bash rodar_clipes_bons.sh   saida: lab/jobs_teste/clipes_bons/<id>/ + resumo.tsv
RAIZ=F:/Projetos_2/Visualizer_2027; R=/f/Projetos_2/Visualizer_2027
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
OUT=$R/lab/jobs_teste/clipes_bons; mkdir -p "$OUT"; printf "id\texit\ttotal_s\trender_s\tper_frame_s\tbytes\tatraso_ms\tcorr\n" > "$OUT/resumo.tsv"
# id|audio|json de analise|t0
JOBS="lua_agua|too_sweet.mp3|TOO_SWEET__SAMPLE|10
aneis_ciano|too_sweet.mp3|TOO_SWEET__SAMPLE|10
corredor_violeta|too_sweet.mp3|TOO_SWEET__SAMPLE|10
tunel_runico|too_sweet.mp3|TOO_SWEET__SAMPLE|10
planeta_azul|too_sweet.mp3|TOO_SWEET__SAMPLE|10
galeria_agua|too_sweet.mp3|TOO_SWEET__SAMPLE|10
aneis_ciano|heyya.mp3|Outkast___Hey_Ya__Remix|20"
while IFS='|' read ID AU AN T0; do
  TAG=$ID; [ "$AU" = heyya.mp3 ] && TAG=${ID}_heyya
  D=$OUT/$TAG; mkdir -p "$D"
  until powershell -NoProfile -Command "if ((Get-Process blender -ErrorAction SilentlyContinue | Where-Object {\$_.Id -ne 5744}).Count -gt 0) {exit 1} else {exit 0}"; do sleep 20; done
  echo "{\"schema\":\"3dv.render_spec.v0.1\",\"job_id\":\"clip_$TAG\",\"kind\":\"preview_clip\",\"template\":{\"id\":\"$ID\"},\"formato\":\"9x16\",\"fps\":30,\"resolucao_pct\":50,\"amostras\":16,\"motor\":\"EEVEE\",\"janela\":{\"t0_s\":$T0,\"dur_s\":8},\"midia\":{\"audio\":\"$RAIZ/lab/jobs_teste/audio/$AU\"},\"analise\":{\"schema\":\"3dv.audio_analysis.v0.2\",\"path\":\"$RAIZ/lab/export/$AN.full.v02.json\"},\"saida\":{\"pasta\":\"$RAIZ/lab/jobs_teste/clipes_bons/$TAG/out\",\"mux_audio\":true}}" > "$D/spec.json"
  T=$(date +%s)
  "$B" -b --factory-startup --python $R/scripts/blender/lab_tpl20/rodar_job.py -- spec=$RAIZ/lab/jobs_teste/clipes_bons/$TAG/spec.json > "$D/log.txt" 2>&1; EX=$?
  MP4=$(ls "$D"/out/*.mp4 2>/dev/null | head -1); LIN="-\t-\t-\t-\t-"
  if [ $EX -eq 0 ] && [ -n "$MP4" ]; then
    "$B" -b --factory-startup --python $R/scripts/blender/lab_tpl20/verifica_video.py -- "$MP4" "$D/verif.json" > "$D/verif_log.txt" 2>&1
    LIN=$(node -e 'const fs=require("fs");const t=JSON.parse(fs.readFileSync(process.argv[1])).timings_s;let v={};try{v=JSON.parse(fs.readFileSync(process.argv[2]))}catch(e){};const s=v.sincronia||{};console.log([t.render,t.per_frame_avg,fs.statSync(process.argv[3]).size,s.atraso_video_ms,s.correlacao].join("\t"))' "$D/out/result.json" "$D/verif.json" "$MP4")
  fi
  printf "%s\t%d\t%d\t%b\n" "$TAG" $EX $(( $(date +%s) - T )) "$LIN" >> "$OUT/resumo.tsv"
done <<< "$JOBS"
echo FIM >> "$OUT/resumo.tsv"
