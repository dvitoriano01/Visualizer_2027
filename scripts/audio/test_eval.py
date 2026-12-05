# Testes do avaliador e do leitor de MIDI (python puro): python test_eval.py
import os, random, tempfile
from eval_onsets import evaluate, confusion, match
from midi_reader import write_smf, drum_events, notes
# 1) MIDI: 120 BPM, ppq 480 -> semínima = 0,5 s; kick nos tempos 0..3, snare nos 1 e 3, hat em colcheias; velocidade 0 = note off (ignorar)
ev = [(480 * i, 36, 100) for i in range(4)] + [(480, 38, 90), (1440, 38, 90)] + [(240 * i, 42, 60) for i in range(8)] + [(100, 36, 0)]
f = os.path.join(tempfile.gettempdir(), 't_eval.mid'); write_smf(f, ev); d = drum_events(f)
assert d['kick'] == [0.0, 0.5, 1.0, 1.5], d['kick']; assert d['snare'] == [0.5, 1.5]; assert len(d['hat_closed']) == 8 and d['hat_closed'][1] == 0.25
# 2) pareamento: 1 a 1, fp, fn
T = {'kick': [1.0, 2.0, 3.0, 4.0]}; P = {'kick': [1.01, 2.2, 3.04, 3.05, 9.0]}
r = evaluate(T, P, dur_s=10, tol=0.05)['kick']
assert (r['tp'], r['fp'], r['fn']) == (2, 3, 2), r; assert r['fp_per_min'] == 18.0; assert abs(r['err_ms']['mean'] - 25) < 1e-6
# 3) tolerancia: 49 ms entra, 51 ms nao
assert len(match([1.0], [1.049], 0.05)) == 1 and len(match([1.0], [1.051], 0.05)) == 0
# 4) preditos duplicados na mesma janela: so um pareia
assert len(match([1.0], [0.99, 1.01], 0.05)) == 1
# 5) confusao: kick previsto como snare, snare perdido, hat extra
C = confusion({'kick': [1.0], 'snare': [2.0]}, {'snare': [1.0], 'hat': [5.0]}); assert C['kick'] == {'snare': 1} and C['snare'] == {'perdido': 1} and C['extra'] == {'hat': 1}, C
# 6) caso perfeito e jitter aleatorio dentro da tolerancia
random.seed(1); T = {'k': [i * 0.4 for i in range(100)]}; P = {'k': [t + random.uniform(-.04, .04) for t in T['k']]}
r = evaluate(T, P, 40, .05)['k']; assert r['f1'] == 1.0 and r['fp'] == 0
print('todos os testes passaram')
