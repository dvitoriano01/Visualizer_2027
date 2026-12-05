# T1 / 07 — REACOES: cada canal com um VERBO diferente, ataque/decaimento proprios e inercia (molas). Regra 8: o nucleo manda.
# ANIM1 (2026-12-05): o verbo principal saiu do kick (detector fraco na mix) para a GRADE validada por escuta. Ganhos: PARAMS['react'].
#   batida + acento no tempo 1 -> nucleo: scale_punch (mola com overshoot) + pico de emissao/luz; onda que percorre os aneis
#            (atraso = distancia ao nucleo / velocidade) com LED interno; giro da gaiola.   [kick individual: react.kick, 0]
#   contratempo da grade (tempos 2 e 4) x energia mid -> fragmentos do portal: disperse/reassemble.   [snare: react.snare, 0]
#   colcheias da grade x energia high (com gate) -> runas de parede em SEQUENCIA.   [hat: react.hat, 0]
#   baixo (bass_env) -> terreno ondula e sobe; luz grave magenta; nota -> altura/cor do nucleo.
#   leads (lead_env2 x leads_chroma) -> halo de 12 simbolos; troca de acorde e frase de 4 -> giro do halo.
#   voz (vocal_env, FRACO) -> contraluz fria do fim do tunel (intensidade baixa).   sub -> micro-tremor.   energia -> base dos LEDs.
#   estrutura -> tempo 1: empurrao/roll + tremor curto; phrase_4/8: clarao longo do nucleo + corte de plano; mudanca de secao:
#            abertura parcial do portal + clarao; drop: explosao do portal + abertura do tunel + clarao + plano de drop.
# Tudo e bake de keyframes a partir dos sinais (t1_signals.Signals): trocar o JSON/audio = rebuild, cena e materiais iguais.
import math, random
import numpy as np
from mathutils import Vector, Quaternion, Euler
import t1_lib as L
from t1_signals import spring, asym_smooth


def impulses(times, starts, attack, decay):
    out = np.zeros_like(times)
    for t0 in starts:
        d = times - t0
        out = np.maximum(out, np.where(d < 0, np.clip(1 + d / attack, 0, 1), np.exp(-np.maximum(d, 0) / decay)))
    return out


def shifted(times, arr, delay):
    return np.interp(times - delay, times, arr, left=0.0)


def build(ctx):
    P, S = ctx['P'], ctx['S']
    T, dt, fps = S.times, S.dt, S.fps
    F = np.arange(1, S.nf + 1, dtype=np.float64)
    C = S.clip
    g = S.gain
    R = P['react']
    # ANIM1: verbo PRINCIPAL = grade validada (batida + acento no tempo 1); kick/caixa individuais so entram com ganho > 0
    kick = (R['beat'] * S.beat + R['downbeat'] * P['downbeat_accent'] * S.down + R['kick'] * S.kick) * g
    band = S.band
    bb_mid = P['backbeat_mid_floor'] + (1 - P['backbeat_mid_floor']) * band['mid']
    snare = (R['backbeat'] * S.backbeat * bb_mid + R['snare'] * S.snare) * np.maximum(g, 0.55)
    bass_s = spring(np.clip(S.bass, 0, 1) * np.maximum(g, 0.5) * R['bass'], dt, *P['terr_spring'])
    phrase = R['phrase'] * S.phrase
    sec_t = [t for t, l in S.sec_changes if l != 'drop']
    sec_imp = R['section'] * impulses(T, sec_t, 0.06, 0.9)
    sec_long = R['section'] * impulses(T, sec_t, 0.06, 1.6)
    drop_imp = R['section'] * impulses(T, S.drop_starts, 0.06, 0.9) + P['section_flash'] * sec_imp
    drop_long = R['section'] * impulses(T, S.drop_starts, 0.06, 1.6)
    in_drop = asym_smooth(S.in_drop, dt, 0.2, 0.8) * R['section']
    rep = {}
    # controlador AUDIO_BANDS (contrato PARAMETROS_ANIMACAO): sinais por quadro legiveis por drivers / exportaveis a Unreal
    import bpy
    ab = bpy.data.objects.new('AUDIO_BANDS', None); bpy.context.scene.collection.objects.link(ab)
    for k, v in (('beat', S.beat), ('downbeat', S.down), ('bar_phase', S.bar_phase), ('backbeat', S.backbeat), ('phrase', S.phrase),
                 ('section_gain', g), ('energy', band['energy']), ('sub', band['sub']), ('bass_s', band['bass']), ('mid_s', band['mid']),
                 ('high_s', band['high']), ('bass_env', S.bass), ('lead_env', S.lead), ('vocal_env', S.vocal)):
        ab[k] = 0.0
        L.bake(ab, '["%s"]' % k, C(v), F, interp='LINEAR')

    # ---------------- nucleo (kick + baixo + drop)
    core_sp = spring(kick, dt, *P['core_spring'])
    sc = 1.0 + P['core_punch'] * core_sp + 0.18 * drop_imp
    L.bake_vec(ctx['core'], 'scale', np.stack([C(sc)] * 3, 1), F)
    note = np.clip(S.bass_note, -1, 1) * R['bass']
    z = P['core_z'] + P['note_lift'] * spring(note, dt, 1.2, 0.8)
    L.bake(ctx['core'], 'location', C(z), F, index=2)
    heat = (P['heart_base'] * (0.5 + 0.5 * g) + P['heart_kick'] * kick + P['heart_bass'] * bass_s + P['heart_kick'] * 1.5 * drop_imp
            + P['heart_kick'] * P['phrase_heat'] * phrase)
    L.bake(ctx['heart'], '["heat"]', C(heat), F)
    note01 = asym_smooth(np.clip(0.5 + note, 0, 1), dt, 0.05, 0.3)
    L.bake(ctx['heart'], '["note"]', C(note01 * 0.85), F)
    power = P['light_base'] * (0.55 + 0.45 * g) + P['light_kick'] * kick + P['light_drop'] * (drop_imp + P['phrase_light'] * phrase)
    L.bake(ctx['light'], 'energy', C(power), F)
    L.bake(ctx['light_bass'], 'energy', C(P['bass_light_base'] + P['bass_light_gain'] * bass_s), F)
    spin = np.cumsum((P['core_spin'] * (0.6 + 0.4 * g) + 2.5 * kick) * dt)
    L.bake_vec(ctx['cage'], 'rotation_euler', np.stack([C(spin * 0.6), C(spin * 0.2), C(spin)], 1), F)
    L.bake_vec(ctx['frame'], 'rotation_euler', np.stack([C(-spin * 0.3), C(spin * 0.45), C(-spin * 0.7)], 1), F)
    rep['nucleo'] = 'escala max %.2f, luz %.0f-%.0f W' % (C(sc).max(), C(power).min(), C(power).max())

    # ---------------- aneis: onda do kick partindo do nucleo + abertura no drop
    open_ring = spring(in_drop * 0.6 + drop_long * 0.4, dt, 1.2, 0.75)
    for ring in ctx['rings']:
        dz = abs(ring['y'] - P['core_y'])
        delay = dz / P['wave_speed']; amp = math.exp(-dz / P['wave_falloff'])
        kd = shifted(T, kick, delay) * amp
        r = spring(kd, dt, *P['ring_spring'])
        s = 1.0 + P['ring_push'] * r + P['drop_ring_open'] * open_ring * math.exp(-dz / 10.0)
        L.bake(ring['empty'], 'scale', C(s), F, index=0); L.bake(ring['empty'], 'scale', C(s), F, index=2)
        glow = P['led_base'] * (0.4 + 0.6 * g) * (1 - R['energy'] + R['energy'] * 2 * band['energy']) + P['led_gain'] * kd
        for o in ring['segs']:
            L.bake(o, '["glow"]', C(glow), F)
    rep['aneis'] = '%d aneis, atraso max %.2f s' % (len(ctx['rings']), max(abs(r['y'] - P['core_y']) for r in ctx['rings']) / P['wave_speed'])

    # ---------------- fragmentos: snare = disperse/reassemble; drop = explosao + flutuacao
    rnd = random.Random(P['frac_seed'] + 1)
    open_t = P['drop_hold'] * in_drop + (1 - P['drop_hold']) * drop_long + P['section_open'] * sec_long
    open_s = spring(open_t, dt, *P['drop_spring'])
    py = ctx['portal_y']
    for o in ctx['frags']:
        p = Vector(o.location); rad = Vector((p.x, 0, p.z)).normalized()
        d = (rad + Vector((0, -0.55, 0)) + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.35).normalized()
        amp = rnd.uniform(0.6, 1.3); delay = rnd.randint(0, P['frac_delay_max']) / fps
        hz = P['frac_spring'][0] * rnd.uniform(0.8, 1.25)
        x = spring(shifted(T, snare, delay), dt, hz, P['frac_spring'][1])
        dist = P['drop_dist'] * rnd.uniform(0.6, 1.4)
        axis = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized()
        ph = rnd.uniform(0, 6.28); fr = rnd.uniform(0.15, 0.35)
        drift = P['frac_drift'] * (1 + 4 * open_s) * np.sin(2 * math.pi * fr * T + ph)
        # explosao do drop: mais radial (para as paredes) que o snare, para abrir a vista do nucleo
        de = (rad * 1.0 + Vector((0, rnd.uniform(-0.35, 0.15), 0)) + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.2).normalized()
        ms = P['snare_dist'] * amp * x; me_ = dist * open_s
        loc = np.stack([p.x + d.x * ms + de.x * me_ + drift * axis.x, p.y + d.y * ms + de.y * me_ + drift * axis.y,
                        p.z + d.z * ms + de.z * me_ + drift * axis.z], 1)
        rot_a = P['snare_tumble'] * amp * x + P['drop_tumble'] * rnd.uniform(0.5, 1.5) * open_s
        rot = np.stack([axis.x * rot_a, axis.y * rot_a, axis.z * rot_a], 1)
        L.bake_vec(o, 'location', loc[S.pre:S.pre + S.nf], F)
        L.bake_vec(o, 'rotation_euler', rot[S.pre:S.pre + S.nf], F)
        L.bake(o, '["sep"]', C(P['sep_glow'] * np.clip(np.abs(x) * 1.6 + open_s * 0.3, 0, 1.5)), F)
    rep['fraturas'] = '%d pecas, abertura max %.2f' % (len(ctx['frags']), C(open_s).max())

    # ---------------- runas de parede: hat = cintilacao em sequencia
    runes = sorted(ctx['runes'], key=lambda o: (o.parent.location.y, o.matrix_basis.translation.x))
    nr = len(runes); flash = np.zeros((nr, len(T)))
    a_h, d_h = P['env']['hat']
    k = 0
    hi = band['high']
    trig = [(t, R['high'] * float(np.interp(t, T, hi))) for t in S.grid8] + [(e[0], R['hat'] * e[1]) for e in S.hat_ev]
    trig = sorted((t, s) for t, s in trig if s > P['rune_gate'] * max(R['high'], R['hat'], 1e-6))
    for (t0, s) in trig:
        if t0 < T[0] - 1 or t0 > T[-1]:
            continue
        for c in range(P['rune_chase']):
            i = (k + c) % nr; w = s * (1.0 if c == 0 else 0.45)
            dd = T - t0 - c * 0.025
            flash[i] = np.maximum(flash[i], np.where(dd < 0, 0, w * np.exp(-np.maximum(dd, 0) / d_h)))
        k += 1
    gh = np.maximum(g, 0.5)
    for i, o in enumerate(runes):
        L.bake(o, '["glow"]', C(P['rune_base'] * (0.5 + 0.5 * g) + P['rune_flash'] * flash[i] * gh), F)
    rep['runas'] = '%d runas, %d colcheias acesas (gate high %.2f)' % (nr, sum(1 for t, _ in trig if S.t0 <= t < S.t0 + S.nf / fps), P['rune_gate'])

    # ---------------- halo: leads (brilho por classe de altura)
    for pc, o in enumerate(ctx['halo']):
        v = P['halo_base'] + P['halo_gain'] * R['lead'] * S.lead * np.power(np.clip(S.chroma[:, pc], 0, 1), P['chroma_pow']) * np.maximum(g, 0.4)
        L.bake(o, '["glow"]', C(v), F)
    # troca de acorde (events.chord_change, opcional): o halo gira 1/24 de volta com mola; sem o evento, so deriva lenta
    steps = np.zeros_like(T)
    for (tc, s, _) in getattr(S, 'chord_ev', []):
        steps += (T >= tc) * (math.pi / 12)
    for tp in S.phr4:                                                   # frase de 4 compassos: +1/24 de volta extra
        steps += R['phrase'] * (T >= tp) * (math.pi / 12)
    L.bake(ctx['halo_empty'], 'rotation_euler', C(0.04 * (T - T[0]) + spring(steps, dt, 1.5, 0.7)), F, index=1)
    # contraluz fria (fim do tunel): voz, intensidade baixa (vocal_env e FRACO)
    L.bake(ctx['rim'].data, 'energy', C(P['rim_power'] * (1 + P['vocal_rim_gain'] * R['vocal'] * S.vocal)), F)
    rep['voz'] = 'contraluz %.0f-%.0f W' % (C(P['rim_power'] * (1 + P['vocal_rim_gain'] * R['vocal'] * S.vocal)).min(), C(P['rim_power'] * (1 + P['vocal_rim_gain'] * R['vocal'] * S.vocal)).max())
    rep['halo'] = '%d trocas de acorde no trecho' % sum(1 for e in getattr(S, 'chord_ev', []) if S.t0 <= e[0] < S.t0 + S.nf / fps)

    # ---------------- terreno: baixo (onda que corre do nucleo + elevacao)
    ids = ctx['terrain_ids']; ter = ctx['terrain']
    amp = P['terr_amp_base'] + P['terr_amp_gain'] * bass_s
    fase = np.cumsum((P['terr_speed'] + P['terr_speed_gain'] * bass_s) * dt)
    for key, arr in (('Amp', amp), ('Fase', fase), ('Lift', P['terr_lift'] * bass_s)):
        L.bake(ter, 'modifiers["T1_Onda"].properties.inputs.%s.value' % ids[key], C(arr), F)
    rep['terreno'] = 'amp %.2f-%.2f m' % (C(amp).min(), C(amp).max())

    # ---------------- camera: planos (cortes em phrase), drop, empurrao no tempo 1, tremor do kick
    shots, t_clip0, t_clip1 = P['shots'], S.t0, S.t0 + S.nf / fps
    cuts = [t for t in S.cuts if t_clip0 + 0.8 < t < t_clip1 - 0.5 and all(abs(t - d) > 1.2 for d in S.drop_starts)]
    # no drop: corte extra a cada N tempos 1 (PARAMS drop_cut_bars), energia de edicao maior que no resto
    for d0 in S.drop_starts:
        dbs = [t for t in S.downbeats if t > d0 + 1.2 and S.label_at(t) == "drop"]
        cuts += [t for j, t in enumerate(dbs) if (j + 1) % P["drop_cut_bars"] == 0 and t_clip0 + 0.8 < t < t_clip1 - 0.5]
    cuts = sorted(set(cuts))
    seq = sorted([(t, 'cut') for t in cuts] + [(t, 'drop') for t in S.drop_starts if t_clip0 < t < t_clip1])
    bounds = [(T[0], shots[0])]; si = 0
    for t, kind in seq:
        if kind == 'drop': bounds.append((t, P['drop_shot']))
        else: si += 1; bounds.append((t, shots[si % len(shots)]))
    db = [t for t in S.downbeats if T[0] <= t <= T[-1]]
    push = spring(impulses(T, db, 0.03, 0.25) * np.maximum(g, 0.4), dt, *P['beat_spring'])
    roll_imp = np.zeros_like(T)
    for j, t in enumerate(db):
        roll_imp += (1 if j % 2 else -1) * np.where(T >= t, np.exp(-np.maximum(T - t, 0) / 0.3), 0) * (T >= t)
    roll_s = spring(roll_imp, dt, *P['beat_spring'])
    trem = asym_smooth(R['sub'] * np.clip((band['sub'] - P['sub_gate']) / (1 - P['sub_gate']), 0, 1) + 0.6 * R['downbeat'] * S.down * g, dt, 0.005, 0.12)
    speed = 0.5 + 0.5 * g + 0.8 * drop_long
    locs, rots, lens = np.zeros((len(T), 3)), np.zeros((len(T), 3)), np.zeros(len(T))
    seg_id = np.zeros(len(T), dtype=int)
    prev = None
    for b in range(len(bounds)):
        t0b, shot = bounds[b]; t1b = bounds[b + 1][0] if b + 1 < len(bounds) else T[-1] + 1
        m = (T >= t0b) & (T < t1b) if b else (T < t1b)
        idx = np.where(m)[0]
        if not len(idx): continue
        seg_id[idx] = b
        travel = np.cumsum(speed[idx] * dt)
        base = np.array(shot['loc'])[None, :] + np.array(shot['vel'])[None, :] * travel[:, None]
        tgt = Vector(shot['target'])
        for n_, i in enumerate(idx):
            pos = Vector(base[n_])
            fwd = (tgt - pos).normalized()
            pos = pos + fwd * P['beat_push'] * push[i]
            ph = 2 * math.pi * P['shake_freq'] * T[i]
            pos += Vector((math.sin(ph), math.sin(ph * 1.31 + 1.7), math.sin(ph * 0.83 + 0.4))) * P['shake_amp'] * trem[i]
            q = fwd.to_track_quat('-Z', 'Y')
            roll = shot['roll'] + P['beat_roll'] * roll_s[i] + P['shake_rot'] * trem[i] * math.sin(ph * 1.13)
            q = q @ Quaternion((0, 0, 1), roll)
            q = q @ Quaternion((1, 0, 0), P['shake_rot'] * trem[i] * math.sin(ph * 0.71 + 2.0))
            e = q.to_euler('XYZ', prev) if prev is not None else q.to_euler('XYZ')
            prev = e
            locs[i] = pos; rots[i] = e; lens[i] = shot['lens'] * (1 - 0.10 * drop_imp[i])
    # keys por quadro + chaves de subquadro nos cortes (o borrao de movimento nao mistura planos)
    cl, cr, cn = C(locs), C(rots), C(lens)
    sid = C(seg_id)
    fr_all, L_all, R_all, N_all = [], [], [], []
    for i in range(S.nf):
        if i > 0 and sid[i] != sid[i - 1]:
            fr_all += [F[i] - 0.7, F[i] - 0.3]
            L_all += [cl[i - 1], cl[i]]; R_all += [cr[i - 1], cr[i]]; N_all += [cn[i - 1], cn[i]]
        fr_all.append(F[i]); L_all.append(cl[i]); R_all.append(cr[i]); N_all.append(cn[i])
    cam = ctx['cam']
    L.bake_vec(cam, 'location', np.array(L_all), fr_all, interp='LINEAR')
    L.bake_vec(cam, 'rotation_euler', np.array(R_all), fr_all, interp='LINEAR')
    L.bake(ctx['cam_data'], 'lens', np.array(N_all), fr_all, interp='LINEAR')
    ncuts = int((np.diff(sid) != 0).sum())
    rep['camera'] = '%d cortes no trecho (%s), %d tempos 1' % (ncuts, P['cut_event'], sum(1 for t in db if t_clip0 <= t < t_clip1))
    ctx['report'] = rep
    return rep
