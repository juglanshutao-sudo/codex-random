"""Render the original score into time-aligned mono stems and the continuous edition."""
import json
import subprocess
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
RATE = 24000
VOICES = ((2, 4, 6), (3, 5, 7))
NAMES = ('C', 'C♯', 'D', 'E♭', 'E', 'F', 'F♯', 'G', 'A♭', 'A', 'B♭', 'B')
# Each cell is (implied MIDI note, beats, gesture, phrase dynamic).
MOVEMENTS = [
    ('The invitation', '留一把椅子', .72, '两次短促的敲门之后，长音为迟来的第二个声部留出位置。', [
        (45,3,'knock',.80),(45,3,'enter',.90),(48,1,'lean',.75),(47,2,'late',.76),
        (43,3,'enter',.79),(0,1,'rest',0),(45,2,'lean',.84),(52,1,'late',.76),
        (50,2,'enter',.84),(48,1,'lean',.73),(47,2,'late',.78),(45,5,'together',.92)]),
    ('Passing notes', '桌下传信', .48, '一个声音递出短句，另一个在拍缝里接住。重复的音每次把重音让给不同的人。', [
        (45,2,'pass',.83),(48,1,'snap',.76),(50,2,'answer',.94),(52,2,'pass',.79),
        (50,1,'snap',.70),(48,2,'answer',.88),(43,2,'pass',.77),(47,1,'snap',.74),
        (48,3,'together',.84),(0,1,'rest',0),(52,1,'snap',.77),(55,2,'answer',.90),
        (53,2,'pass',.84),(52,1,'snap',.80),(50,2,'answer',.85),(48,2,'pass',.73),
        (47,1,'snap',.70),(43,2,'answer',.75),(45,4,'enter',.85)]),
    ('After the room', '散场以后', .91, '开场的三个音缓缓折返。末尾只剩偶数分音，最后一把空椅子留在休止中。', [
        (52,3,'bow',.84),(50,2,'late',.73),(48,3,'bow',.78),(0,1,'rest',0),
        (47,2,'lean',.70),(43,3,'bow',.74),(45,4,'together',.90),(0,1,'rest',0),
        (48,2,'late',.65),(47,2,'bow',.60),(45,4,'depart',.66),(45,3,'echo',.47)])]
# Fractions of each note's duration, allowing independent entries and articulations.
GESTURES = {
    'knock': ([(0,.21),(.35,.61)],[]), 'enter': ([(0,.97)],[(.25,.95)]),
    'lean': ([(0,.81)],[(.04,.92)]), 'late': ([(.17,.92)],[(0,.82)]),
    'together': ([(0,.97)],[(0,.97)]), 'pass': ([(0,.43),(.64,.85)],[(.32,.71)]),
    'answer': ([(.33,.76)],[(0,.30),(.63,.95)]), 'snap': ([(0,.52)],[(.44,.89)]),
    'bow': ([(.04,.97)],[(0,.86)]), 'depart': ([(.07,.96)],[(0,.54)]),
    'echo': ([(0,.80)],[]), 'rest': ([],[])}
def encode(path, pcm):
    subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar',str(RATE),'-ac','1','-i','-',
                    '-c:a','flac','-compression_level','8',str(path)],input=pcm.astype('<i2').tobytes(),check=True)
def envelope(t, length, voice, chapter):
    attack = min(length*.26, (.047,.095,.22)[chapter] * (1.25 if voice else .82))
    release = min(length*.30, (.11,.08,.30)[chapter])
    return np.sin(np.pi/2*np.minimum(1,t/attack))**2 * np.sin(np.pi/2*np.clip((length-t-1/RATE)/release,0,1))**2
def render():
    (ROOT/'audio').mkdir(exist_ok=True)
    movements, album = [], []
    for chapter,(title,zh,beat,description,cells) in enumerate(MOVEMENTS):
        seconds = round(.12+sum(n[1] for n in cells)*beat+.45,3)
        stems = np.zeros((2,round(seconds*RATE)))
        events, notes, now = [], [], .12
        for index,(midi,beats,gesture,level) in enumerate(cells):
            span = beats*beat
            freq = 440*2**((midi-69)/12) if midi else 0
            label = NAMES[midi%12]+str(midi//12-1) if midi else '休止'
            notes.append(dict(start=round(now,4),end=round(now+span,4),hz=round(freq,5),name=label))
            for voice,entries in enumerate(GESTURES[gesture]):
                for a,b in entries:
                    i,j = round((now+a*span)*RATE),round((now+b*span)*RATE)
                    t = np.arange(j-i)/RATE
                    weights = ([.213,.083,.040],[.183,.080,.037])[voice]
                    # A soft strike decays toward the held note; the second player swells late.
                    contour = (.60+.40*np.exp(-t/.26)) if voice==0 else (.71+.29*np.minimum(1,t/.33))
                    env = envelope(t,len(t)/RATE,voice,chapter) * level * contour
                    for partial,weight in zip(VOICES[voice],weights):
                        phase = ((index%4)*.24+voice*.63)*partial
                        stems[voice,i:j] += weight * env * np.sin(2*np.pi*freq*partial*t+phase)
                    events.append(dict(voice=voice,start=round(i/RATE,5),end=round(j/RATE,5),note=index))
            now += span
        pcm = np.rint(stems*32767).astype(np.int16)
        mix = pcm.astype(np.int32).sum(axis=0)
        assert np.max(abs(mix))<32767
        files = []
        for voice,name in enumerate(('felt','reed')):
            file = f'audio/{chapter+1}-{name}.flac'
            encode(ROOT/file,pcm[voice])
            files.append(file)
        album.append(mix.astype(np.int16))
        movements.append(dict(title=title,zh=zh,beat=beat,description=description,seconds=seconds,
                              notes=notes,events=events,files=files))
    encode(ROOT/'audio'/'the-absent-bass.flac',np.concatenate(album))
    (ROOT/'score.json').write_text(json.dumps(movements,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
if __name__ == '__main__':
    render()
