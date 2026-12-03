"""Exercise documented rejection boundaries before generation."""
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from geometry import load

original=json.loads(Path('input/nights.json').read_text())
with TemporaryDirectory() as folder:
    path=Path(folder)/'mutant.json'
    for name,change,size,paper in [
        ('paper too thick',{},[168,128],.80),
        ('sheet too large',{},[200,128],.20),
        ('unworkable card web',{},[120,90],.45),
        ('narrow ridge',{'width':.3},[168,128],.20),
        ('ambiguous polarity',{'sign':0},[168,128],.20),
        ('nonfinite input',{'width':float('nan')},[168,128],.20)]:
        edited=copy.deepcopy(original)
        edited['works'][0]['strokes'][0].update(change)
        path.write_text(json.dumps(edited))
        try:
            load(path,size,paper)
        except ValueError as exc:
            print(f'{name}: {exc}')
        else:
            raise AssertionError(f'Unexpectedly accepted {name}')
