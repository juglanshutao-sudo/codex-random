"""Replay a browser session against its three original PNGs into a new folder."""
import argparse
import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from src.reader import edit, scan, write_wav
from src.score import NAMES, RATE, SECONDS

def load_session(path, sources):
    if path.stat().st_size > 128 * 1024:
        raise ValueError('session exceeds 128 KiB')
    recipe = json.loads(path.read_text())
    if not isinstance(recipe, dict) or recipe.get('format') != 'slit-orchestra/1':
        raise ValueError('unsupported session format')
    hashes = [hashlib.sha256(source.read_bytes()).hexdigest() for source in sources]
    if hashes != recipe.get('sources'):
        raise ValueError('session source hashes do not match these optical plates')
    cuts = recipe.get('cuts')
    cursor = recipe.get('cursor')
    if type(cursor) is not int or not 0 <= cursor <= 3*SECONDS*RATE:
        raise ValueError('invalid playhead')
    if not isinstance(cuts, list) or len(cuts) > 256:
        raise ValueError('invalid cut list')
    for i, cut in enumerate(cuts, 1):
        if not isinstance(cut, dict) or any(type(cut.get(k)) is not int for k in ('movement','from','to')):
            raise ValueError(f'invalid cut {i}')
        if not (0 <= cut['movement'] < 3 and 0 <= cut['from'] < cut['to'] <= SECONDS*RATE
                and cut['to']-cut['from'] <= RATE and cut.get('tool') in ('mute','widen','comb')):
            raise ValueError(f'invalid cut {i}')
    return recipe

def render(session, plate_dir, output):
    if output.exists():
        raise ValueError('choose a new output directory')
    sources = [plate_dir/(name+'.png') for name in NAMES]
    recipe = load_session(session,sources)
    with tempfile.TemporaryDirectory(dir=output.parent) as directory:
        work = Path(directory)
        result = work/'edition'
        result.mkdir()
        plates = result/'plates'
        plates.mkdir()
        for source in sources:
            shutil.copyfile(source, plates/source.name)
        for i, cut in enumerate(recipe['cuts']):
            path = plates/sources[cut['movement']].name
            next_image = work/f'cut-{i}.png'
            edit(path,next_image,cut['from']/RATE,cut['to']/RATE,cut['tool'])
            next_image.replace(path)
        samples = scan([plates/source.name for source in sources])
        write_wav(result/'edited.wav', samples)
        if output.exists():raise ValueError('output directory now exists')
        result.rename(output)
    return len(recipe['cuts']), len(samples)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('session',type=Path)
    p.add_argument('plates',type=Path)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    try:
        n,total=render(args.session,args.plates,args.output)
        print(f'{n} cuts; three optical plates and {total} PCM samples written to {args.output}')
    except (ValueError,OSError) as error:
        p.exit(2,f'{p.prog}: {error}\n')
