# E1: caminhos das 6 faixas (mix + stems reais). Espelha test_export_envelopes.py (somente leitura daquele).
import json
ROOT = 'F:/Projetos_2/Visualizer_2027'; ANA = ROOT + '/assets/audio/analysis'; SEP = ROOT + '/lab/sep'; SR = 44100
SW = 'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/'
ST = ROOT + '/reference/Audio Reference/Stems/'
ORDER = ['Sweet', 'Candy_Shop', 'Love_Missile', 'Freaky_1', 'Mambo', 'Private_Idaho']
def mix_path(nm):
    return SW + 'SWEET DISPOSITION [AUDIO TEST] EDIT.wav' if nm == 'Sweet' else json.load(open(f'{ANA}/gt_{nm}.json', encoding='utf-8'))['mix']
def stem_dir(nm):
    return SW if nm == 'Sweet' else ST + json.load(open(f'{ANA}/gt_{nm}.json', encoding='utf-8'))['stems']
