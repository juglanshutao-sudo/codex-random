"""Self-contained regression and optional upstream fixture check, no network."""
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from profile_io import Profile, read_profile
from phase_math import compare

HERE = Path(__file__).resolve().parent
HASHES = ['003781ffce8538b0d6e095717683cad8740f36768eed312a2433354f19e7e9aa',
          'cdda2adb779b7e82601de61f61a9acf45980479bfdeccb06d3cf205974fe1ef1',
          '96dc9f56ee20dbee40f6d1096bea0b9fe847318d3e0383f414950425f1d998fc',
          '785b920b2e843b09c77ee0f86e94c987ef19edff496056400da7046919decf8d']

def run(a,b,out,*options,code=0):
    r = subprocess.run([sys.executable,'-B',str(HERE/'roast.py'),str(a),str(b),'--out',str(out),*options],
                       capture_output=True,text=True)
    assert r.returncode==code,(r.returncode,r.stderr)
    if code==0:
        return json.loads((out/'summary.json').read_text())
    return r.stderr

def check_sensitivity(a,b,folder,recorded):
    result = folder/'uncertainty'
    run(a,b,result,'--candidates',str(HERE/'examples'/'markings.json'))
    for file in recorded.iterdir():
        assert file.read_bytes()==(result/file.name).read_bytes(),file
    def read(dirname,name):
        with (dirname/'sensitivity'/name).open(encoding='utf-8',newline='') as f:
            return list(csv.DictReader(f))
    summary = read(result,'ranges.csv')[1]
    assert summary['duration_direction']==summary['temp_direction']=='出现正负反转'
    assert (float(summary['min_delta_s']),float(summary['max_delta_s']))==(-10,30)
    assert abs(float(summary['min_signed_C'])+.5873644378)<1e-7
    assert abs(float(summary['max_signed_C'])-3.6143005353)<1e-7
    cases = read(result,'cases.csv')
    assert len(cases)==15 and sum(row['kind']=='实录对照' for row in cases)==3
    anchor = next(row for row in read(result,'anchors.csv') if row['case']=='复烘转黄提前' and row['batch']=='B' and row['event']=='DRYe')
    assert anchor['recorded_s']=='300.0' and anchor['applied_s']=='280.0' and '行' in anchor['recorded_source']
    holes = read(result,'gaps.csv')
    for row in holes:
        if row['B_gap']=='长间隔':
            assert (float(row['B0_s']),float(row['B1_s']))==(430,460)
    assert len(holes)==10
    print('PASS 4 个候选，原始六件逐字节不变；褐变时差 −10…+30 秒，均差 −0.5874…+3.6143 °C。')
    spec = folder/'alt.json'
    spec.write_text(json.dumps([{'name':'覆盖边界','reason':'对照采样窗两端','A':{'DRYe':-355,'CHARGE':-120}}]))
    run(a,b,folder/'off-data','--candidates',str(spec))
    dry=read(folder/'off-data','ranges.csv')[0]
    assert dry['no_temp_count']=='1' and dry['temp_direction']=='仅有覆盖者同向'
    assert any(r['A_gap']=='采样范围外' for r in read(folder/'off-data','gaps.csv'))
    spec.write_text(json.dumps([{'name':'倒序','reason':'负例','B':{'FCs':-300}}]))
    fail=folder/'bad-mark'
    assert '破坏事件顺序' in run(a,b,fail,'--candidates',str(spec),code=2) and not fail.exists()
    print('PASS 候选无共同观测时标注缺口与无法判断；事件倒序拒绝发布。')

def check(folder,upstream):
    a,b = [HERE/'examples'/s for s in ('A.csv','B.csv')]
    report = folder/'first'
    data = run(a,b,report)
    assert data['gap_windows']==2
    assert abs(data['phases'][1]['common_fraction']-.875)<1e-12
    assert data['phases'][2]['mean_abs_C'] < 1e-6
    assert '已存在' in run(a,b,report,code=2)
    print('PASS 示例报告：2 个有归因的缺口；褐变覆盖 87.5%；保护已有输出。')
    check_sensitivity(a,b,folder,report)
    md = HERE/'examples'/'mapped'
    mapped = run(md/'baseline.csv',md/'repeat.csv',folder/'mapped','--map',str(md/'columns.json'))
    assert [s['delta_s'] for s in mapped['phases']]==[10,0,0]
    assert all(s['mean_abs_C']<1e-11 for s in mapped['phases'])
    print('PASS 外置事件、中文列与双温标：首段 10 → 20 秒、三阶段相位温差为零。')
    local = folder/'inputs'
    shutil.copytree(md, local)
    side = local/'events-A.csv'
    lines = side.read_text().splitlines()
    lines.insert(2, '')
    # A quoted, two-line unrecognised note is a single logical record.
    lines.insert(3, '"observer\nremark",5')
    side.write_text('\n'.join(lines)+'\n')
    moved = run(local/'baseline.csv',local/'repeat.csv',folder/'gapped','--map',str(local/'columns.json'))
    assert moved['A']['events']['DRYe']['sources']==['events-A.csv 行 6']
    assert moved['phases']==mapped['phases']
    print('PASS 外置事件物理行：空行和两行引用记录后，DRYe 精确定位至第 6 行。')
    test = folder/'missing.csv'
    s = a.read_text().replace('DRYe:04:35','DRYe:').replace('DRY End','')
    test.write_text(s)
    assert '缺少事件 DRYe' in run(test,b,folder/'fail',code=2)
    assert not (folder/'fail').exists()
    test.write_text(a.read_text().replace('DRYe:04:35','DRYe:04:36'))
    assert '时刻冲突' in run(test,b,folder/'fail',code=2)
    print('PASS 缺转黄和元数据／事件行冲突均拒绝出表。')
    for name,va,vb in [('cross',[0,0,0,0],[-1,1,1,1]),('empty',[None]*4,[2]*4)]:
        def prof(vals):
            return Profile('',[0,10,20,30],vals,[0,10,20,30],{})
        stats,rows,gaps=compare(prof(va),prof(vb),15)
        q=stats[0]
        if name=='cross':
            assert q['mean_abs_C']==.5 and q['mean_B_minus_A_C']==0 and q['abs_area_A_Cs']==5
        else:
            assert q['mean_abs_C'] is None and q['common_fraction']==0 and len(gaps)==3
    print('PASS 穿零绝对积分与全阶段无观测。')
    if upstream:
        files = [Path(upstream)/f'profile{i}.csv' for i in range(1,5)]
        for f,h in zip(files,HASHES):
            assert hashlib.sha256(f.read_bytes()).hexdigest()==h,f
        for pair in ((0,1),(1,3)):
            data=run(files[pair[0]],files[pair[1]],folder/f'case{pair}')
            print(f'PASS 上游 profile{pair[0]+1} / profile{pair[1]+1}，B−A 秒 {[x["delta_s"] for x in data["phases"]]}，B 时钟进位 {len(data["B"]["clock_carries"])}。')
        scenario_report=folder/'native-sensitivity'
        native=run(files[1],files[3],scenario_report,'--candidates',str(HERE/'examples'/'markings.json'))
        assert [q['delta_s'] for q in native['phases']]==[86,-121,-70]
        with (scenario_report/'sensitivity'/'ranges.csv').open(encoding='utf-8',newline='') as f:
            results=list(csv.DictReader(f))
        assert [(float(q['min_delta_s']),float(q['max_delta_s'])) for q in results]==[(66,106),(-141,-101),(-85,-55)]
        assert all(q['duration_direction']=='方向一致' for q in results)
        print('PASS 上游 profile2/4 + 同组假设偏移，三个阶段时差方向均保持，褐变 −141…−101 秒。')
        assert '缺少事件 DRYe' in run(files[0],files[2],folder/'missing-native',code=2)
        print('PASS 上游 profile3 缺 DRYe 已定位。')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as directory:
        check(Path(directory),sys.argv[1] if len(sys.argv)>1 else None)
