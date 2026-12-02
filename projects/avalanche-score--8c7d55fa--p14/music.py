"""Turn each physical wave into one attack (and optional sympathetic voices)."""
import math
import wave

import numpy as np

from avalanche import initial_bed, settle


def check_score(score):
    n = score['size']
    if type(n) is not int or not 1 <= n <= 16:
        raise ValueError('size must be an integer in 1..16')
    if score['rate'] not in (22050, 44100, 48000) or type(score['seed']) is not int:
        raise ValueError('invalid rate or seed')
    if score.get('orientation','original') not in ('original','mirror'):
        raise ValueError('unknown orientation')
    if len(score['acts']) != 3:
        raise ValueError('the score requires three movements')
    for act in score['acts']:
        if act['voice'] not in ('wood', 'reed', 'glass'):
            raise ValueError('unknown instrument')
        if not 30 <= act['bpm'] <= 240 or not 1 <= act['beats'] <= 128:
            raise ValueError('invalid tempo or movement length')
        if not act['roots'] or not act['scale'] or not all(
                type(i) is int and 0 <= i <= 64 for i in act['roots']) or not all(
                type(i) is int and 0 <= i < 12 for i in act['scale']):
            raise ValueError('invalid pitch material')
        previous = -1
        for beat, x, y, grains in act['drops']:
            if not (previous < beat < act['beats'] and beat >= 0):
                raise ValueError('drop beats must increase within each act')
            if not all(type(i) is int for i in (x,y,grains)) or not (
                    0 <= x < n and 0 <= y < n and 1 <= grains <= 64):
                raise ValueError('drop coordinates or mass out of range')
            previous = beat
    if [a['id'] for a in score['acts']] != ['I','II','III']:
        raise ValueError('movement IDs must be I, II, III')


def compile_score(score):
    check_score(score)
    n, rate = score['size'], score['rate']
    grid = initial_bed(n, score['seed'])
    orientation = score.get('orientation', 'original')
    if orientation == 'mirror':
        grid = [row[::-1] for row in grid]
    header = dict(format=1, orientation=orientation, title=score['title'], size=n, rate=rate, seed=score['seed'],
                  initial=[row[:] for row in grid], acts=[])
    drops = []
    start = 0
    for act in score['acts']:
        sec = 60 / act['bpm']
        end = start + round(act['beats'] * sec * rate)
        header['acts'].append(dict(id=act['id'], title=act['title'], voice=act['voice'],
                                   start=start, end=end))
        for j, (beat,x,y,grains) in enumerate(act['drops']):
            if orientation == 'mirror':
                x = n-1-x
            before = sum(map(sum, grid))
            grid[y][x] += grains
            waves = settle(grid)
            next_beat = (act['drops'][j+1][0] if j+1 < len(act['drops']) else act['beats'])
            # Elastic subdivision. Leave air before the next attack.
            step = min(sec * 0.29, (next_beat - beat) * sec * .8 / max(1, len(waves)))
            root = act['roots'][int(beat//4) % len(act['roots'])]
            drop_id = f"{act['id']}.{j+1:02}"
            drop = dict(id=drop_id, beat=beat, xy=[x,y], add=grains, before=before,
                        after=sum(map(sum, grid)), at=start+round(beat*sec*rate), waves=waves)
            drops.append(drop)
            for k, event in enumerate(waves):
                sites = event['sites']
                cx = sum(i%n for i in sites)/len(sites)
                cy = sum(i//n for i in sites)/len(sites)
                degree = round(n-1-cy) + (0,2,1,3)[k%4]
                octave, index = divmod(degree, len(act['scale']))
                note = root + act['scale'][index] + 12*octave
                gain = (.32 + .055 * math.log2(len(sites))) / (1 + k*.035)
                pan = 0.12 + 0.76 * cx / max(1, n-1)
                voices = [dict(kind=act['voice'], midi=note, pan=round(pan,5), gain=round(gain,5))]
                if k == 0:
                    voices.append(dict(kind='foot', midi=root-12, pan=.5, gain=.37))
                if event['lost']:
                    voices.append(dict(kind='rim', midi=min(note+12,94), pan=round(1-pan,5),
                                       gain=round(.05 + .026*math.log2(1+event['lost']),5)))
                event.update(id=f"{drop_id}.{k+1:02}", at=drop['at']+round(k*step*rate),
                             voices=voices)
        start = end
    header.update(frames=start+2*rate, final=grid, drops=drops)
    return header


def tone(voice, rate):
    freq = 440 * 2**((voice['midi']-69)/12)
    kind = voice['kind']
    duration = {'wood': .53, 'reed': .32, 'glass': 1.45, 'foot': .82, 'rim': .38}[kind]
    t = np.arange(round(duration*rate)) / rate
    phase = 2*math.pi*freq*t
    # All oscillators and envelopes are generated here; no sampled instruments.
    if kind == 'wood':
        sound = (np.sin(phase)*np.exp(-8*t) +
                 .42*np.sin(2.76*phase)*np.exp(-23*t) +
                 .16*np.sin(4.07*phase)*np.exp(-39*t))
    elif kind == 'reed':
        vibrato = .20*np.sin(2*math.pi*5.4*t)
        sound = (np.sin(phase+vibrato) + .29*np.sin(3*(phase+vibrato)) +
                 .11*np.sin(5*(phase+vibrato))) * np.exp(-10*t) * (1-np.exp(-65*t))
    elif kind == 'glass':
        sound = (np.sin(phase)*np.exp(-3.8*t) + .35*np.sin(2.012*phase)*np.exp(-4*t) +
                 .21*np.sin(3.93*phase)*np.exp(-7*t))
    elif kind == 'foot':
        sound = np.sin(phase + .9*(1-np.exp(-22*t))) * np.exp(-5.8*t)
    else:
        sound = np.sin(phase + .8*np.sin(phase*1.43)*np.exp(-23*t)) * np.exp(-16*t)
    # A short release makes explicit event truncation safe even on low notes.
    envelope = np.minimum(t/.005, 1) * np.minimum((duration-t)/.024, 1)
    return sound * envelope * voice['gain']


def pcm(ledger):
    length, rate = ledger['frames'], ledger['rate']
    mix = np.zeros((length,2))
    for drop in ledger['drops']:
        for event in drop['waves']:
            at = event['at']
            for voice in event['voices']:
                sound = tone(voice, rate)[:length-at]
                angle = voice['pan'] * math.pi / 2
                mix[at:at+len(sound),0] += sound * math.cos(angle)
                mix[at:at+len(sound),1] += sound * math.sin(angle)
    # Two quiet cross-channel early reflections, sourced only from played notes.
    for delay, gain in ((.071,.12), (.123,.065)):
        offset = round(delay*rate)
        mix[offset:] += gain * mix[:-offset,::-1].copy()
    mix = np.tanh(.93*mix)
    peak = np.abs(mix).max()
    if peak:
        mix *= .89*32767/peak
    return np.rint(mix).astype('<i2')


def write_wav(path, ledger):
    with wave.open(str(path), 'wb') as out:
        out.setparams((2,2,ledger['rate'],0,'NONE','not compressed'))
        out.writeframes(pcm(ledger).tobytes())
