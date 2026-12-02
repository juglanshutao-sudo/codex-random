"""Run public CLI three times per control, check the expected blocking rows."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parent
EXPECTED={'equivalent.ttf':[], 'equivalent.woff':[], 'lost-liga.ttf':['fi-on'],
          'lost-mark.ttf':['accent'], 'lost-anchor.ttf':['accent'], 'lost-init.ttf':['joining']}


def probe():
    records={}
    with TemporaryDirectory() as work:
        work=Path(work)
        fonts=work/'fonts'
        subprocess.run([sys.executable,str(ROOT/'fixtures.py'),str(fonts)],check=True)
        for name, blocked in EXPECTED.items():
            samples=[]
            digests=[]
            for repeat in range(3):
                out=work/f'{name}-{repeat}'
                cli=[sys.executable,str(ROOT/'audit.py'),str(fonts/'source.ttf'),str(fonts/name),
                     str(ROOT/'examples/phrases.tsv'),str(out)]
                result=subprocess.run(cli,capture_output=True,text=True)
                assert result.returncode == int(bool(blocked)), (name,result.stderr,result.stdout)
                raw=(out/'report.json').read_bytes()
                digests.append(hashlib.sha256(raw).hexdigest())
                data=json.loads(raw)
                sample={r['id']:r['differences'] for r in data['rows'] if r['differences']}
                assert list(sample)==blocked,(name,sample)
                samples.append(sample)
            assert len(set(digests))==1
            records[name]=dict(exit=result.returncode,sha256=digests,blocked=samples[0],
                                source_sha=data['source']['sha256'],candidate_sha=data['candidate']['sha256'])
            if name=='equivalent.ttf':
                assert any(a['gid']!=b['gid'] for r in data['rows'] for a,b in zip(r['source'],r['candidate']))
        assert records['lost-anchor.ttf']['blocked']['accent'][0]['reasons']==['offset']
        assert 'candidate_notdef' in records['lost-mark.ttf']['blocked']['accent'][0]['reasons']
        assert records['lost-liga.ttf']['blocked']['fi-on'][0]['span']==[0,2]
        assert records['lost-init.ttf']['blocked']['joining'][0]['span']==[0,1]
    return records


if __name__=='__main__':
    print(json.dumps(probe(),indent=2,ensure_ascii=False))
