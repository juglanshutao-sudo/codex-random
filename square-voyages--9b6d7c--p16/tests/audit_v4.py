"""Fault-inject the actual 450-row generator. Emit reproducible per-field evidence."""
from collections import Counter
from contextlib import redirect_stdout
import csv
from io import StringIO
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src import voyages
from certificate import CertificateError

original=voyages.solve
experiment=str(ROOT/'tests/experiment.py')
# Nontrivial three-square input; reversing R U gives a different, valid word.
regular=dict(h=[2,1,3],v=[3,2,1],sheet=1,x='1/2',y='1/3',dx=1,dy=1)
corner=dict(regular,y='1/2')
scaled=dict(regular,dx=4,dy=2)
long=dict(h=[2,3,4,1],v=[1,3,2,4],sheet=1,x='1/2',y='1/3',dx=1,dy=1)
split=dict(h=[2,1,3,4],v=[3,2,1,4],sheet=1,x='1/2',y='1/3',dx=1,dy=1)


def corrupt(cert,path,value):
    keys=path.split('.')
    obj=cert
    for k in keys[:-1]:
        obj=obj[int(k) if k.isdigit() else k]
    key=keys[-1]
    obj[int(key) if key.isdigit() else key]=value


cases=[
    ('base_period','0',None),
    ('base_period','1',scaled),
    ('primitive',[2,1],regular),
    ('word',['U','R'],regular),
    ('orbit',[1,3,2],regular),
    ('unit_permutation',[3,1,2],regular),
    ('word',['U'],corner),
    ('unit_permutation',[1,2,3],corner),
    ('orbit',[1],corner),
    ('vertex.class',2,corner),
    ('vertices.0.id',2,regular),
    ('vertices.0.angle_turns',2,regular),
    ('vertices.0.corners.0','2:SW',regular),
    ('components.0.chi',0,regular),
    ('components.0.genus',1,regular),
    ('components.0.vertices',[1,2,3],long),
    ('components.1.sheets',[3],split),
    ('components.0.commutator_cycles',[[1,2,3]],regular),
    ('input.sheet',True,regular),
    ('unexpected',5,regular),
]
print('scope,corrupted_field,expected_result,data_rows_written_before_rejection')
for path,value,when in cases:
    changes=[]
    def faulty(data):
        cert=original(data)
        if when is None or data==when:
            corrupt(cert,path,value)
            changes.append(1)
        return cert
    output=StringIO()
    with patch.object(voyages,'solve',faulty), redirect_stdout(output):
        try:
            runpy.run_path(experiment,run_name='__main__')
        except CertificateError as err:
            diagnostic=str(err)
            if 'input=' not in diagnostic:
                raise AssertionError('missing diagnostic input') from err
        else:
            raise AssertionError(f'accepted corruption in {path}')
    if len(changes)!=1:
        raise AssertionError(f'{path}: expected rejection at first affected row')
    print(f'{"all" if when is None else "selected"},{path},rejected,{len(output.getvalue().splitlines())-1}')

with redirect_stdout(StringIO()) as buffer:
    runpy.run_path(experiment,run_name='__main__')
clean=buffer.getvalue()
assert clean.encode('utf-8')==(ROOT/'evidence/experiment.csv').read_bytes()
counts=Counter(row['base_only_correct'] for row in csv.DictReader(StringIO(clean)))
assert counts=={'yes':117,'no':273,'inapplicable':60},counts
print('valid_rows=450, base_correct=117, base_early=273, vertex=60; CSV byte-identical')
