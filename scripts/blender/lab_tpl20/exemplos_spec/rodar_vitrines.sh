#!/usr/bin/env bash
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
cd /f/Projetos_2/Visualizer_2027
for F in 9x16 16x9; do
  "$B" -b --factory-startup --python scripts/blender/lab_tpl20/rodar_job.py -- spec=F:/Projetos_2/Visualizer_2027/lab/jobs_teste/vitrine_$F/spec.json > lab/jobs_teste/vitrine_$F/log.txt 2>&1
  echo "fim $F exit=$?" >> lab/jobs_teste/vitrines_status.txt
done
