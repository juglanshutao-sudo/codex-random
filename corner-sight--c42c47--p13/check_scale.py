"""Exercise every 3x3 viewpoint and larger fields, with both signed ray directions."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import subprocess
from time import perf_counter

from check_field import audit
from field import compare
from geometry import first_hit, walk


ROOT = Path(__file__).resolve().parent


def bench(label, grid, origin):
    begin = perf_counter()
    report = compare(grid, origin)
    build_ms = round(1000*(perf_counter()-begin),2)
    begin = perf_counter()
    checked = audit(json.loads(json.dumps(report)))
    audit_ms = round(1000*(perf_counter()-begin),2)
    # The V1 plate evaluated each target separately; run it once per policy.
    begin = perf_counter()
    walls={(x,y) for y,row in enumerate(grid) for x,c in enumerate(row) if c=='#'}
    for y,row in enumerate(grid):
        for x,c in enumerate(row):
            if c=='#':
                continue
            code=report['rows'][y][x]
            for policy,visible_codes in [('open','+!'),('closed','+')]:
                direct = first_hit(walk(origin,(x,y)),walls,policy) is None
                if direct != (code in visible_codes):
                    raise AssertionError((label,(x,y),policy))
    baseline_ms = round(1000*(perf_counter()-begin),2)
    return dict(name=label, dimensions=[len(grid[0]),len(grid)],origin=origin, counts=report['counts'],
                build_ms=build_ms, independent_audit_ms=audit_ms, v1_two_separate_fields_ms=baseline_ms, **checked)


def main():
    observers = cases = 0
    for mask in range(512):
        grid = [''.join('#' if mask >> (3*y+x) & 1 else '.' for x in range(3)) for y in range(3)]
        for y,row in enumerate(grid):
            for x,c in enumerate(row):
                if c == '.':
                    audit_result = audit(compare(grid,(x,y)))
                    observers += 1
                    cases += audit_result['both_directions_policy_checks']
    room=['.'*16 for _ in range(12)]
    # Large rectangular diagnostic with a cluster of four pillars near the origin.
    pillars = {(63,46),(65,49),(67,49),(63,51)}
    large=[''.join('#' if (x,y) in pillars else '.' for x in range(128)) for y in range(96)]
    libtcod=json.loads((ROOT/'examples/libtcod-gallery.json').read_text())['grid']
    sample=json.loads((ROOT/'examples/gallery.json').read_text())['grid']
    runs=[bench('gallery',sample,(0,0)),bench('empty-room',room,(7,5)),
          bench('libtcod-1.24.0',libtcod,(28,8)),bench('four-pillars',large,(64,48))]
    enclosed = json.loads((ROOT/'examples/quiet-room.json').read_text())['grid']
    runs.append(bench('enclosed-room',enclosed,(3,2)))
    assert runs[-1]['counts'] == dict(both_visible=15,open_only=0,both_blocked=0,walls=20)
    assert runs[1]['changed_targets'] == 0 and runs[0]['changed_targets'] == 6
    with TemporaryDirectory(prefix='.field-',dir=ROOT) as temp:
        temp=Path(temp)
        scene=temp/'room.json'; scene.write_text(json.dumps(dict(grid=room)))
        report=temp/'field.json'
        def invoke(script,args,code):
            p=subprocess.run([sys.executable,str(ROOT/script),*map(str,args)],capture_output=True,text=True)
            if p.returncode != code:
                raise AssertionError((args,p.returncode,p.stdout,p.stderr))
            return (p.stdout+p.stderr).strip().replace(str(temp),'$OUT').replace(str(ROOT),'$PROJECT')
        output=invoke('sight.py',['compare',scene,'--from',7,5,'--json',report],0)
        checks={'zero_change':output,'reopen':invoke('check_field.py',[report],0)}
        svg=temp/'zero.svg'
        invoke('sight.py',['compare',scene,'--from',7,5,'--svg',svg],0)
        assert '全部目标在两种规则下判定一致' in svg.read_text()
        checks['refuse_overwrite']=invoke('sight.py',['compare',scene,'--from',7,5,'--json',report],2)
        checks['outside']=invoke('sight.py',['compare',scene,'--from',-1,0],2)
        checks['wall']=invoke('sight.py',['compare',ROOT/'examples/gallery.json','--from',3,0],2)
        bad=json.loads(report.read_text());bad['rows'][0]='!'*16
        report.write_text(json.dumps(bad))
        checks['tampered']=invoke('check_field.py',[report],2)
        # Verify checked-in outputs against the normal CLI views.
        for fmt in ('json','svg'):
            target=temp/f'sample.{fmt}'
            invoke('sight.py',['compare',ROOT/'examples/gallery.json','--from',0,0,'--'+fmt,target],0)
            assert target.read_bytes()==(ROOT/f'examples/corner-difference.{fmt}').read_bytes()
    print(json.dumps(dict(three_by_three=dict(masks=512,observers=observers,policy_direction_checks=cases),
                          benchmarks=runs,cli=checks),indent=2,ensure_ascii=False))


if __name__=='__main__':
    main()
