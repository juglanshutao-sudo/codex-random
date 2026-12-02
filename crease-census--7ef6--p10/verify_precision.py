"""V2 regression, exercised through the user's importer and exporter."""
import json
from decimal import Decimal
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parent


def command(filename,*args):
    return subprocess.run([sys.executable,str(ROOT/'census.py'),str(filename),'--json',*args],
                          capture_output=True,text=True)


def run():
    path=ROOT/'examples/microunits.fold'
    with TemporaryDirectory() as tmp:
        target=Path(tmp)/'reopened.fold'
        expected=json.loads(command(ROOT/'examples/pair.fold','--cap','128').stdout)
        result=command(path,'--cap','128','--export',str(target),'--index','17')
        assert result.returncode==0,result.stderr
        assert json.loads(result.stdout)==expected
        original=json.loads(path.read_text(),parse_float=Decimal)
        output=json.loads(target.read_text(),parse_float=Decimal)
        assert original['vertices_coords']==output['vertices_coords']
        assert output['vertices_coords'][0][0]==Decimal('999999999999.000001')
        assert json.loads(command(target).stdout)['candidates']==[expected['candidates'][17]]
        bad=Path(tmp)/'duplicate.fold'
        # Collapse only vertex 0 onto 1 at decimal-token precision.
        bad.write_text(path.read_text().replace('[999999999999.000001, 999999999999.000001]',
                                                '[999999999999.000002, 999999999999.000001]',1))
        rejected=command(bad)
        assert rejected.returncode==2 and 'duplicate' in rejected.stderr
    print('V2: scale 1e-6, translation 999999999999: all 32 candidates and diagnostic reports identical.')
    print('V2: 12 exact decimal coordinate pairs preserved as numbers; candidate 17 reopened; true duplicate rejected.')


if __name__=='__main__':
    run()
