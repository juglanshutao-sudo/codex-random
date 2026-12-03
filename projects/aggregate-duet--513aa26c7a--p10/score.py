"""Row transformations, complementary pairs, beat allocation and voice leading."""
from itertools import accumulate

PPQ = 480

class ScoreError(ValueError):
    pass

def demand(condition, reason):
    if not condition:
        raise ScoreError(reason)

def integer(value, lo, hi):
    return type(value) is int and lo <= value <= hi

def row_forms(row):
    demand(isinstance(row, list) and len(row) == 12 and
           all(integer(pc, 0, 11) for pc in row),
           "row 需要十二个 0–11 的整数音级")
    demand(set(row) == set(range(12)), "row 有重号或缺号，每个音级须恰用一次")
    forms = {}
    for index in range(12):
        for family, sign in [('P', 1), ('I', -1)]:
            notes = tuple((index + sign * (x - row[0])) % 12 for x in row)
            forms[f'{family}{index}'] = notes
            reverse_family = 'R' if family == 'P' else 'RI'
            forms[f'{reverse_family}{index}'] = notes[::-1]
    return forms

def pairs(forms, upper):
    demand(isinstance(upper, str) and upper in forms, f"无效上声部形态 {upper}")
    top = forms[upper]
    matches = {}
    for label, notes in forms.items():
        if all(set(top[i:i+6]).isdisjoint(notes[i:i+6]) for i in (0, 6)):
            matches.setdefault(notes, []).append(label)
    return [{'labels': names, 'trivial': notes == top[::-1], 'pcs': list(notes)}
            for notes, names in matches.items()]

def pitches(pcs, register, previous):
    demand(isinstance(register, list) and len(register) == 2 and
           all(integer(x, 0, 127) for x in register) and register[0] <= register[1],
           "音域须为从低到高的两个 MIDI 音高 0–127")
    low, high = register
    middle = (low + high) / 2
    # Lexicographic cost: first minimize total travel, then prefer the centre.
    states = {previous: (0, 0, ())}
    for pc in pcs:
        candidates = range(low + (pc - low) % 12, high + 1, 12)
        demand(len(candidates), f"音域 {register} 容不下音级 {pc}")
        next_states = {}
        for pitch in candidates:
            next_states[pitch] = min(
                (travel + (abs(pitch-last) if last is not None else 0),
                 off_center + abs(pitch-middle), path + (pitch,))
                for last, (travel, off_center, path) in states.items())
        states = next_states
    return min(states.values())[2]

def durations(weights, beats):
    demand(isinstance(weights, list) and len(weights) == 12 and
           all(integer(w, 1, 32) for w in weights), "每声部 rhythm 须有十二个 1–32 的整数权重")
    lengths = []
    for offset, span in zip((0, 6), beats):
        rhythm = weights[offset:offset + 6]
        total = sum(rhythm)
        # Round cumulative boundaries directly so endpoint error cannot drift.
        boundaries = [0] + [(2 * s * span * PPQ + total) // (2 * total)
                             for s in accumulate(rhythm)]
        lengths.extend(b-a for a, b in zip(boundaries, boundaries[1:]))
    return lengths

def header(score):
    demand(isinstance(score, dict) and score.get('format') == 'aggregate-duet/1',
           "需要 aggregate-duet/1 乐稿")
    demand(isinstance(score.get('title'), str) and score['title'].strip(), "缺少乐稿标题 title")
    demand(integer(score.get('bpm'), 48, 240), "bpm 须在 48–240 之间")
    demand(isinstance(score.get('sections'), list) and 1 <= len(score['sections']) <= 16
           and all(isinstance(s, dict) for s in score['sections']), "sections 需要 1–16 个乐段对象")
    return row_forms(score.get('row'))

def compile_score(score):
    forms = header(score)
    events, certificates = [], []
    start, previous = 0, [None, None]
    for i, section in enumerate(score['sections'], 1):
        title = section.get('title')
        demand(isinstance(title, str) and title.strip(), f"第 {i} 段缺少标题")
        upper, lower = section.get('upper'), section.get('lower')
        options = pairs(forms, upper)
        selection = next((p for p in options if lower in p['labels']), None)
        demand(selection is not None, f"第 {i} 段 {lower} 未锁定或不与 {upper} 互补")
        beats = section.get('half_beats')
        demand(isinstance(beats, list) and len(beats) == 2 and
               all(integer(b, 1, 12) for b in beats), f"第 {i} 段 half_beats 须为两个 1–12 的整数")
        for ch, (voice, label) in enumerate([('upper', upper), ('lower', lower)]):
            lengths = durations(section.get(voice + '_rhythm'), beats)
            line = pitches(forms[label], section.get(voice + '_range'), previous[ch])
            tick = start
            for j, (pitch, length) in enumerate(zip(line, lengths)):
                velocity = (84, 68)[ch] + (10 if j in (0, 6) else (3 if j % 3 == 0 else 0))
                gate = max(1, length * (94 if j in (5, 11) else 87) // 100)
                events.append(dict(section=i, channel=ch, pitch=pitch, start=tick,
                                   end=tick + gate, slot_end=tick + length, velocity=velocity))
                tick += length
            previous[ch] = line[-1]
        for j, offset in enumerate((0, 6)):
            a, b = forms[upper][offset:offset+6], forms[lower][offset:offset+6]
            finish = start + PPQ * beats[j]
            certificates.append(dict(section=i, title=title, half=j+1, start=start, end=finish,
                                     upper=upper, lower=lower, upper_order=list(a), lower_order=list(b),
                                     aggregate=sorted(a+b), trivial=selection['trivial']))
            start = finish
    return events, certificates
