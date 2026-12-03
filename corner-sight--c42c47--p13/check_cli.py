"""Exercise public entry points and save their stdout/stderr plus actual exit codes."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent


def exercise(work):
    cases = []
    base = json.loads((ROOT / 'examples/gallery.json').read_text(encoding='utf8'))

    def save(name, data):
        (work / name).write_text(json.dumps(data, ensure_ascii=False), encoding='utf8')

    def call(args, code, contains):
        cmd = [sys.executable, str(ROOT / 'sight.py'), *args]
        p = subprocess.run(cmd, cwd=work, capture_output=True, text=True,
                           env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
        combined = (p.stdout + p.stderr).strip()
        if p.returncode != code or any(fragment not in combined for fragment in contains):
            raise AssertionError((args, p.returncode, combined))
        cases.append(dict(args=args, exit=p.returncode, output=combined))

    save('scene.json', base)
    call(['run', 'scene.json', '--report', 'report.json'], 0, ['12 条策略断言，0 条失败'])
    saved = (work / 'report.json').read_bytes()
    call(['run', 'scene.json', '--report', 'report.json'], 2, ['report.json'])
    assert saved == (work / 'report.json').read_bytes()
    report = json.loads(saved)
    assert report == json.loads((ROOT / 'examples/witness.json').read_text(encoding='utf8'))
    for policy in ('open', 'closed'):
        call(['replay', 'report.json', '--query', 'twin-corner', '--policy', policy,
              '--step', '2', '--svg', f'{policy}.svg'], 0,
             ['t=1/2', '本刻挡墙 (1,2) (2,1)' if policy == 'closed' else '本刻挡墙 —'])
        svg = work / f'{policy}.svg'
        assert ET.parse(svg).getroot().attrib['role'] == 'img'
        assert svg.read_bytes() == (ROOT / f'examples/twin-{policy}.svg').read_bytes()
    for name in ('single-corner', 'partition'):
        for policy in ('open', 'closed'):
            call(['replay', 'report.json', '--query', name, '--policy', policy, '--step', '1',
                  '--svg', f'{name}-{policy}.svg'], 0, [name, '本刻挡墙'])
            desc = ET.parse(work / f'{name}-{policy}.svg').find('{http://www.w3.org/2000/svg}desc')
            if desc is None or policy not in desc.text:
                raise AssertionError(name)
    for q, policy, step, expected in [('twin-corner','closed','0','t=0'), ('twin-corner','closed','3','t=5/6'),
                                      ('self','open','0','t=0')]:
        call(['replay','report.json','--query',q,'--policy',policy,'--step',step], 0, [expected])
    changed = copy.deepcopy(base)
    changed['grid'][4] = '....#...'
    save('closed-window.json', changed)
    call(['run','closed-window.json','--report','changed.json'], 1, ['FAIL  window / open',
         'FAIL  window / closed', 't=1/2 (4,4)', '2 条失败'])
    call(['replay','changed.json','--query','window','--policy','closed'], 0, ['t=1/2 (4,4)'])
    # Same geometry, current event and first contact. Only expectations change.
    accepted = copy.deepcopy(changed)
    next(q for q in accepted['queries'] if q['id'] == 'window')['expect'] = dict(open=False, closed=False)
    save('accepted-window.json', accepted)
    call(['run','accepted-window.json','--report','accepted.json'], 0, ['0 条失败'])
    for report_name, expected, status in [('changed','可见','失败'), ('accepted','受阻','通过')]:
        wanted = ['目标受阻', f'设计预期 {expected}', f'断言{status}', '原因 进入墙格', '本刻挡墙 —', '全段首挡 t=1/2 (4,4)']
        call(['replay',report_name+'.json','--query','window','--policy','open','--step','0',
              '--svg',report_name+'.svg'], 0, wanted)
        image = ET.parse(work / (report_name+'.svg')).getroot()
        desc = image.find('{http://www.w3.org/2000/svg}desc').text
        for frag in ['目标受阻', f'设计预期 {expected}', f'断言{status}', '本刻挡墙 —', '全段首挡 t = 1/2', '(4, 4)', '进入墙格']:
            assert frag in desc, (frag, desc)
        visible_text = ' '.join(e.text or '' for e in image.iter('{http://www.w3.org/2000/svg}text'))
        assert f'{expected}  /  {status}' in visible_text and '目标受阻' in visible_text
    assert (work / 'changed.svg').read_bytes() != (work / 'accepted.svg').read_bytes()
    for name, key, value, fragments in [
        ('outside','from',[-1,0],['queries[0].from','越界']),
        ('wall','to',[3,0],['queries[0].to','位于墙格']),
        ('bad-axis','to',[True,0],['queries[0].to','两个整数']),
        ('bad-expect','expect',{'open':1,'closed':False},['queries[0].expect','布尔值'])]:
        bad = copy.deepcopy(base)
        bad['queries'][0][key] = value
        save(name + '.json', bad)
        call(['run',name+'.json'], 2, fragments)
    for name, row, fragments in [('ragged','.', ['grid[1]', '宽']), ('bad-cell','...x....',['grid[1][3]'])]:
        bad = copy.deepcopy(base)
        bad['grid'][1] = row
        save(name+'.json', bad)
        call(['run',name+'.json'], 2, fragments)
    (work/'invalid.json').write_text('{\n]',encoding='utf8')
    call(['run','invalid.json'],2,['第 2 行第 1 列'])
    call(['replay','report.json','--query','absent','--policy','open'],2,['无此断言'])
    call(['replay','report.json','--query','self','--policy','open','--step','1'],2,['越界'])
    report['results'][0]['events'][2]['grazed'].pop()
    save('tampered.json', report)
    call(['replay','tampered.json','--query','twin-corner','--policy','open'], 2, ['见证与内嵌地图重算结果不符'])
    real_scene = json.loads((ROOT / 'examples/libtcod-gallery.json').read_text(encoding='utf8'))
    save('libtcod.json', real_scene)
    call(['run','libtcod.json'],0,['6 条策略断言，0 条失败','t=3/10 (29,8)','t=1/2 (29,8)'])
    return cases


if __name__ == '__main__':
    with TemporaryDirectory(prefix='.p13-check-', dir=ROOT) as folder:
        print(json.dumps(exercise(Path(folder)),ensure_ascii=False,indent=2))
