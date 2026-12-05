"""Habilita o laboratorio (pacotes em lab/site, ignorado pelo Git) no Python do Blender: import lab_env  (antes de importar librosa/torch/etc).
Os pacotes entram NO FIM do sys.path: o numpy do Blender continua mandando."""
import sys
LAB = r'F:/Projetos_2/Visualizer_2027/lab/site'
if LAB not in sys.path: sys.path.append(LAB)
