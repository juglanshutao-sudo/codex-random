from pathlib import Path
import sys
source=Path(__file__).with_name('p07-probe.py').read_text()
exec(source.split('with TemporaryDirectory() as tmp:')[0])
def chord(kind,n):
    return ''.join(note('C',kind,i>0) for i in range(n))
def trans(scope,amt):
    return '<attributes><transpose'+(' number="'+scope+'"' if scope else '')+'><chromatic>'+str(amt)+'</chromatic></transpose></attributes>'
with TemporaryDirectory() as d:
    inp=Path(d)/'input.musicxml'
    for name, bars in [('balanced',[chord('start',2),chord('stop',2)]),
            ('imbalances cancelling across time',[chord('start',1),chord('stop',2),chord('start',2),chord('stop',1)]),
            ('global then staff same measure',[trans('',-2)+note('D','start')+trans('2',0)+note('C','stop')]),
            ('staff then global same measure',[trans('2',-2)+note('D','start')+trans('',0)+note('C','stop')])]:
        inp.write_text(build(*bars))
        rc,r=cli(inp)
        print(name,rc,[(k,v["sounding_semitone"]) for k,v in r["locations"].items()],[(f["code"],f["severity"]) for f in r["findings"]])
