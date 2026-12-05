# Teste da OITAVA DO BPM (bench sintetico 24 arquivos + faixas reais com BPM conhecido) e de CHROMA/TONALIDADE (Sweet = si menor; chroma de leads
# da mix x chroma do stem Leads). EXPERIMENT 2026-12-05. Uso: blender -b --factory-startup --python test_music_tempo_key.py -- [faixas extras...]
import sys, os, json, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import tempo, grid, music
from analyser.onsets import detect_drums
ROOT = r'F:/Projetos_2/Visualizer_2027/'; D = r'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/'
P = json.load(open(ROOT + 'assets/audio/bench/tuned4.json')); a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
REF = {k: v['ref'] for k, v in json.load(open(ROOT + 'assets/audio/analysis/beats_eval.json')).items()}; REF['SWEET DISPOSITION [AUDIO TEST] EDIT'] = 129.0
for g in glob.glob(ROOT + 'assets/audio/analysis/gt_*.json'): G = json.load(open(g)); REF[os.path.splitext(os.path.basename(G['mix']))[0]] = G['bpm_label']
out = {'octave': {}, 'key': {}, 'chroma': {}}
ok = lambda est, tru: abs(est - tru) / tru < 0.02

def octave(path, truth):
    x, sr = librosa.load(path, sr=44100, mono=True); tr = tempo.track(x, sr); b = grid.extend_beats(tr['beats'], len(x) / sr)
    ev = detect_drums(x, sr, P); dr = {c: [dict(t=t, strength=s) for t, s in ev[c]] for c in ev}; oc = music.tempo_octave(tr['bpm'], b, dr)
    alts = [oc['bpm']] + oc['octave_alternatives']
    return dict(truth=truth, base=round(tr['bpm'], 2), new=oc['bpm'], rule=oc['rule'], off_ratio=oc['snare_beat_rate'], base_ok=ok(tr['bpm'], truth), new_ok=ok(oc['bpm'], truth),
                in_alts=any(ok(v, truth) for v in alts)), x, sr, b

for jf in sorted(glob.glob(ROOT + 'assets/audio/bench/bench_*.json')):
    m = json.load(open(jf)); r, *_ = octave(os.path.join(os.path.dirname(jf), m['arquivo']), m['bpm']); out['octave']['bench/' + m['arquivo']] = r
songs = [D + 'SWEET DISPOSITION [AUDIO TEST] EDIT.wav'] + [json.load(open(g))['mix'] for g in sorted(glob.glob(ROOT + 'assets/audio/analysis/gt_*.json'))] + [f for f in glob.glob(ROOT + 'reference/Audio Reference/Musicas/*.mp3') if os.path.splitext(os.path.basename(f))[0] in REF and f not in [json.load(open(g))['mix'] for g in glob.glob(ROOT + 'assets/audio/analysis/gt_*.json')]] + a
for f in songs:
    nm = os.path.splitext(os.path.basename(f))[0]; r, x, sr, b = octave(f, REF.get(nm, 0) or 1.0); out['octave'][nm] = r
    if nm.startswith('SWEET'):
        _, _, Cb = music.leads_chroma(x, sr, b); ys, _ = librosa.load(D + 'Leads-B minor-129bpm-440hz_[SWEET_DISPOSITION_EDIT].mp3', sr=44100, mono=True); _, _, Gb = music.leads_chroma(ys, sr, b)
        y22 = librosa.resample(x, orig_sr=sr, target_sr=22050); Cr = librosa.feature.chroma_cqt(y=y22, sr=22050, hop_length=512)
        fr = np.clip(librosa.time_to_frames(b, sr=22050, hop_length=512), 0, Cr.shape[1] - 1); Crb = librosa.util.sync(Cr, fr, aggregate=np.median)[:, 1:len(b)]
        cos = lambda A, B_: np.sum(A * B_, 0) / (np.linalg.norm(A, axis=0) * np.linalg.norm(B_, axis=0) + 1e-9); act = np.linalg.norm(Gb, axis=0) > 0.2 * np.percentile(np.linalg.norm(Gb, axis=0), 95)
        n = min(Cb.shape[1], Gb.shape[1], Crb.shape[1]); act = act[:n]
        out['chroma']['sweet_leads_cos_base_chroma_cqt_mix'] = round(float(cos(Crb[:, :n], Gb[:, :n])[act].mean()), 3)
        out['chroma']['sweet_leads_cos_new_hpss_c3'] = round(float(cos(Cb[:, :n], Gb[:, :n])[act].mean()), 3)
        out['chroma']['sweet_leads_argmax_acc_base'] = round(float(np.mean(Crb[:, :n].argmax(0)[act] == Gb[:, :n].argmax(0)[act])), 3)
        out['chroma']['sweet_leads_argmax_acc_new'] = round(float(np.mean(Cb[:, :n].argmax(0)[act] == Gb[:, :n].argmax(0)[act])), 3)
        print('CHROMA', out['chroma'])
    _, _, Cb = music.leads_chroma(x, sr, b); kb = music.estimate_key([Cb]); kr = music.estimate_key([librosa.feature.chroma_cqt(y=librosa.resample(x, orig_sr=sr, target_sr=22050), sr=22050, hop_length=512)])
    out['key'][nm] = dict(new=kb['key'], new_second=kb['second'], new_margin=kb['margin'], relative_ambiguous=kb['relative_ambiguous'], base_chroma_full=kr['key'])
    print('%-40s oct base %6.2f new %6.2f truth %6.1f (%s, off %.2f) | key new %s (2a %s, m %.3f) base %s' % (nm[:40], r['base'], r['new'], r['truth'], r['rule'][:5], r['off_ratio'], kb['key'], kb['second'], kb['margin'], kr['key']))
O = out['octave']; bench = [k for k in O if k.startswith('bench/')]; real = [k for k in O if not k.startswith('bench/')]
for grp, ks in (('bench', bench), ('real', real)):
    out['octave']['_resumo_' + grp] = dict(n=len(ks), base_ok=sum(O[k]['base_ok'] for k in ks), new_ok=sum(O[k]['new_ok'] for k in ks), in_alts=sum(O[k]['in_alts'] for k in ks))
    print('OITAVA', grp, out['octave']['_resumo_' + grp])
for k in bench: print('  %-34s base %6.2f new %6.2f truth %d off %.2f' % (k[6:40], O[k]['base'], O[k]['new'], O[k]['truth'], O[k]['off_ratio']))
json.dump(out, open(ROOT + 'assets/audio/analysis/music_tempo_key_eval.json', 'w'), indent=1)
