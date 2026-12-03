"""A/B listening sheet. Audition each version at its own tempo and register."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import wave
from score import compile_score, demand, PPQ
from sound import waveform, RATE

GAP = RATE // 2

def append_ab(path, a, b):
    starts, lengths = [], []
    with wave.open(str(path), 'wb') as output:
        output.setparams((2, 2, RATE, 0, 'NONE', 'not compressed'))
        for i, take in enumerate([a,b]):
            if i:
                output.writeframes(b'\x00' * GAP * 4)
            starts.append(output.getnframes())
            with wave.open(str(take), 'rb') as clip:
                assert clip.getparams()[:3] == (2, 2, RATE)
                lengths.append(clip.getnframes())
                while block := clip.readframes(8192):
                    output.writeframes(block)
    return starts, lengths

def time_in_clip(event, bpm, first_tick, first_frame):
    tempo = round(60_000_000 / bpm)
    def frame(tick):
        return round(tick * tempo * RATE / (PPQ * 1_000_000))
    return first_frame + frame(event['start']) - frame(first_tick)

def note_data(event, first_tick, clip_frame):
    return [event['pitch'] % 12, event['pitch'], event['start'] - first_tick,
            event['end'] - event['start'], clip_frame, f'{clip_frame/RATE:.6f}']

def listen(folder, scores, section, solo):
    demand(scores[0].get('row') == scores[1].get('row'), 'A/B 对读需要相同的原始音列及顺序')
    ch = {'upper':0, 'lower':1}[solo]
    excerpts, first_ticks, takes = [], [], []
    with TemporaryDirectory(dir=folder) as raw:
        tmp = Path(raw)
        for i, score in enumerate(scores):
            demand(1 <= section <= len(score['sections']), f"{'AB'[i]} 稿没有第 {section} 段")
            events, _ = compile_score(score)
            selected = [e for e in events if e['section'] == section]
            first_tick = min(e['start'] for e in selected)
            first_ticks.append(first_tick)
            excerpts.append(selected)
            limits = waveform(tmp/f'{i}-duet.wav', selected, score['bpm'])
            waveform(tmp/f'{i}-solo.wav', [e for e in selected if e['channel'] == ch], score['bpm'])
            s = score['sections'][section-1]
            takes.append(dict(label='AB'[i], title=score['title'], section_title=s['title'],
                              upper=s['upper'], lower=s['lower'], bpm=score['bpm'],
                              score_start_tick=first_tick, preview_limits=limits))
        starts, lengths = append_ab(folder/'duet-ab.wav', tmp/'0-duet.wav', tmp/'1-duet.wav')
        solo_timing = append_ab(folder/f'{solo}-ab.wav', tmp/'0-solo.wav', tmp/'1-solo.wav')
        if solo_timing != (starts, lengths):
            raise ValueError('A/B 独奏和合奏的时轴不一致')
    for i, take in enumerate(takes):
        take.update(clip_start_frame=starts[i], clip_frames=lengths[i],
                    clip_start_seconds=starts[i]/RATE, clip_seconds=lengths[i]/RATE)
    changes = {'upper':0, 'lower':0}
    with (folder/'notes.tsv').open('w', encoding='utf-8', newline='') as f:
        table = csv.writer(f, delimiter='\t', lineterminator='\n')
        fields = ['pc','midi','tick','gate_ticks','ab_frame','ab_seconds']
        table.writerow(['voice','note','half','changed'] +
                       [f'{label}_{field}' for label in ('A','B') for field in fields])
        for channel, voice in enumerate(['upper','lower']):
            lines = [[e for e in take if e['channel'] == channel] for take in excerpts]
            for j,(a,b) in enumerate(zip(*lines)):
                data = []
                for i,e in enumerate((a,b)):
                    pos = time_in_clip(e, scores[i]['bpm'], first_ticks[i], starts[i])
                    data.append(note_data(e, first_ticks[i], pos))
                different = [name for name,k in [('pc',0),('midi',1),('onset',2),('gate',3)]
                             if data[0][k] != data[1][k]]
                if scores[0]['bpm'] != scores[1]['bpm']:
                    different.append('tempo')
                changes[voice] += bool(different)
                table.writerow([voice,j+1,j//6+1,','.join(different) or '='] + data[0] + data[1])
    return dict(section=section, solo=solo, sample_rate=RATE, gap_frames=GAP,
                changed_notes=changes, takes=takes)
