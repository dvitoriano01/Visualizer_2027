import sys; sys.path.insert(0,'F:/Projetos_2/Visualizer_2027/scripts/audio')
import lab_env, json
d=json.load(open('F:/Projetos_2/Visualizer_2027/assets/audio/analysis/export_envelopes_eval.json'))
for tag in ('reverte_t4','baixo3_t9'):
    r=d[tag]; print(tag, list(r.keys()))
    for t,v in r.items():
        if t.startswith('_'): print(t, json.dumps(v)[:600]); continue
        print(t, {k:(v[k]['corr'],v[k]['auc']) for k in ('bass_env','vocal_env_10','lead_env2_10') if k in v})
s=json.load(open('F:/Projetos_2/Visualizer_2027/assets/audio/analysis/synth_mix_eval.json'))
print(json.dumps(s)[:1500])
