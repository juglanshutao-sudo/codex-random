"""Render a side-by-side rehearsal packet for the fully verified single-hold choices."""
import csv
import numpy as np
from repairs import cents, release
from sound import RATE, frame_grid, voice_track, wav


def export(source, witness, attempts, directory):
    (directory/'source.choir').write_text(source, encoding='utf-8')
    (directory/'witness.txt').write_text(witness+'\n', encoding='utf-8')
    with (directory/'choices.tsv').open('w', encoding='utf-8', newline='') as out:
        rows = csv.writer(out, delimiter='\t', lineterminator='\n')
        rows.writerow(('hold_line','voice','pitch','from_event','to_event','from_chord_line','to_chord_line',
                       'onset_beat','score_seconds','from_hz','to_hz','to_over_from','cents',
                       'clip_entry_seconds','audition','full_score'))
        for attempt in attempts:
            edge, score = attempt.hold, attempt.score
            if score is None:
                continue
            before, voice = edge.a.split('.')
            after, _ = edge.b.split('.')
            c1, c2 = score.chords[before], score.chords[after]
            chords, boundaries = frame_grid(score)
            i = list(score.chords).index(after)
            boundary = boundaries[i]
            start = max(boundaries[i-1], boundary - RATE * 5//4)
            end = min(boundaries[i+1], boundary + RATE * 5//4)
            clip = voice_track(score, chords, boundaries, voice)[start:end]
            # A short fade at the cut edges prevents clicks without moving the handover.
            ramp_len = min(RATE//100, len(clip)//2)
            ramp = np.linspace(0, 1, ramp_len)
            clip[:ramp_len] *= ramp
            clip[-ramp_len:] *= ramp[::-1]
            stem = f'L{edge.line:03d}-{voice}'
            audition, revised = stem+'.wav', stem+'.choir'
            wav(directory/audition, clip)
            (directory/revised).write_text(release(source, edge.line), encoding='utf-8')
            rows.writerow((edge.line,voice,c2.pitch[voice],edge.a,edge.b,c1.line,c2.line,c2.start+1,
                           c2.start*60/score.tempo,score.hz[edge.a],score.hz[edge.b],attempt.jump,
                           f'{cents(attempt.jump):+.6f}',f'{(boundary-start)/RATE:.5f}',audition,revised))
