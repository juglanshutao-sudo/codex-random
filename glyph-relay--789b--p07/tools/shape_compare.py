"""Isolate GSUB in the local emoji font and compare real shaping against cmap."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT/'examples/fonts/Signals.ttf'

def run(program, *args, code=0):
    call = subprocess.run([sys.executable,str(ROOT/program),*map(str,args)],capture_output=True,text=True)
    assert call.returncode == code,(call.stdout,call.stderr)
    return call.stdout

def measure():
    with TemporaryDirectory() as temporary:
        work = Path(temporary)
        font_copy = work/'Signals-NoGSUB.ttf'
        with TTFont(ORIGINAL,recalcTimestamp=False) as face:
            del face['GSUB']
            face.save(font_copy)
        # Independently verify that the source and derived font have byte-identical cmap.
        with TTFont(ORIGINAL) as a, TTFont(font_copy) as b:
            assert a.getTableData('cmap') == b.getTableData('cmap')
        source = work/'emoji.txt'
        source.write_bytes('👩‍🔬'.encode())
        samples, traces = [], []
        for face in (ORIGINAL,font_copy):
            report = work/'report.json'
            run('glyph_relay.py','audit','--text',source,'--font',face,'--out',report)
            audit = json.loads(report.read_bytes())
            assert audit['summary']['candidate'] == 1
            traces.append(audit['clusters'][0]['candidates'])
            shaped = json.loads(run('shape_run.py',report,'--run',0,'--font',face))
            samples.append(dict(font=face.name,coverage=audit['summary'],measurement=shaped))
        assert traces[0] == traces[1]
        assert samples[0]['measurement']['glyph_count']==1 and samples[1]['measurement']['glyph_count']>1
        assert all(x['utf8_cluster']==0 for sample in samples for x in sample['measurement']['glyphs'])
        run('shape_run.py',report,'--run',0,'--font',ORIGINAL,code=2)
        return dict(experiment='woman scientist ZWJ with and without the GSUB table',
                    cmap_tables_equal=True,nominal_candidate_traces_equal=True,measurements=samples)

if __name__=='__main__':
    print(json.dumps(measure(),ensure_ascii=False,indent=2))
