"""Re-run exact fixtures, randomized segmented traces, real figure checks and CLI failure recovery."""
import copy
import csv
import json
import math
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from tensile import METRICS, Invalid, groups, read_input, read_session, result, revise

ROOT=Path(__file__).resolve().parent
def close(a,b):
    assert math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-11),(a,b)
def cli(code,*args):
    r=subprocess.run([sys.executable,'-B',str(ROOT/'strip.py'),*map(str,args)],capture_output=True,text=True)
    assert r.returncode==code,(r.stdout,r.stderr,args)
    return r.stdout+r.stderr

def test_math():
    doc=read_input(ROOT/'examples/bench','bench')
    m=doc['members']['MD-01']
    row=result(m)
    for key,target in (('strength_kN_m',2),('work_J',.045),('peak_strain_pct',5/3),('tea_J_m2',50/3)):
        close(row[key],target)
    assert row['peak_sample']==4 and row['break_sample'] is None
    rng=random.Random(1870)
    for _ in range(250):
        n=rng.randint(2,50)
        peak=rng.uniform(2,200)
        x_end=rng.uniform(.1,10)
        xs=sorted(rng.uniform(.001,.999)*x_end for _ in range(n))
        start=rng.uniform(.2,1)
        m['points']=[[x,start+(peak-start)*x/x_end] for x in [0,*xs,x_end]]
        m['points'].extend([[x_end+rng.uniform(.01,1),rng.uniform(0,peak/2)] for _ in range(4)])
        r=result(m)
        close(r['work_J'],(peak+start)*x_end/2000)
        close(r['peak_load'],peak)
    m=copy.deepcopy(read_input(ROOT/'examples/bench','bench')['members']['MD-01'])
    m['points'].append([4,100])
    m['review']['stop']=7
    close(result(m)['work_J'],.045)
    m['review']['stop']=None
    close(result(m)['peak_load'],100)
    for unit,x_factor in [('m',.001),('um',1000)]:
        a=copy.deepcopy(m)
        a['x_unit'],a['y_unit']=unit,'kN'
        a['points']=[[x*x_factor,y*.001] for x,y in m['points']]
        for prop in ('work_J','peak_load','tea_J_m2','strength_kN_m','peak_strain_pct'):
            close(result(a)[prop],result(m)[prop])
    print('PASS 解析梯形、250 组随机非等距线性曲线/非零预载/回退峰后尾、峰值搜索窗口、首次峰平台、单位换算')

def test_report():
    d=read_session(ROOT/'evidence/demo/bench/session.json')
    md=[g for g in groups(d) if g['direction']=='MD' and g['metric']=='strength_kN_m']
    assert [g['n'] for g in md]==[2,1]
    close(md[0]['mean'],1.7);close(md[1]['mean'],2)
    close(result(d['members']['MD-01'])['break_strain_pct'],3.7/180*100)
    close(result(d['members']['CD-01'])['work_J'],.06135)
    assert d['members']['MD-02']['review']['reason'] and len(d['history'])==3
    rows=list(csv.DictReader((ROOT/'evidence/demo/bench/retests.csv').open()))
    assert len(rows)==1 and rows[0]['id']=='MD-02'
    altered=copy.deepcopy(d)
    altered['members']['MD-02']['speed_mm_min']=100
    assert len(list(groups(altered)))==3*2*len(METRICS)
    d=read_session(ROOT/'evidence/demo/published/session.json')
    for ident,reported in [('Fig4-MD',34.1),('Fig4-CD',17.4)]:
        r=result(d['members'][ident])
        assert r['tail_samples']>1 and abs(r['peak_load']-reported)<1
        assert r['work_J'] is None and r['break_sample'] is None
        print(f"{ident}: {len(d['members'][ident]['points'])} 个图上读点，峰 {r['peak_load']:.3f} MPa，正文 {reported} MPa，图线 TEA {r['tea_J_m2']:.2f} J/m²")
    print('PASS MD/CD 分组、剔除前后均值/有效 n、单例 SD 缺测、绝对功缺测、观察断点及物理条件分组')
def test_cli():
    with tempfile.TemporaryDirectory() as t:
        w=Path(t);inp=w/'input';shutil.copytree(ROOT/'examples/bench',inp)
        original=(inp/'curves.csv').read_bytes()
        (inp/'curves.csv').write_bytes(original+b'unknown,2,3\n')
        session=w/'session.json'
        assert '未登记' in cli(2,'import',inp,'--batch','fixture','--out',session)
        assert not session.exists()
        for bad in [b'MD-01,4,NaN\n',b'MD-01,missing,100\n']:
            (inp/'curves.csv').write_bytes(original+bad)
            cli(2,'import',inp,'--batch','fixture','--out',session)
            assert not session.exists()
        (inp/'curves.csv').write_bytes(original)
        cli(0,'import',inp,'--batch','fixture','--out',session)
        old=session.read_bytes()
        cli(2,'import',inp,'--batch','fixture','--out',session)
        assert old==session.read_bytes()
        revised=w/'rev.json'
        for args in [('reject','--note','missing reason'),('accept','--fracture','1','--note','bad sample'),
                     ('accept','--start','50','--note','bad sample'),('accept','--end-search','1','--note','bad interval')]:
            cli(2,'review',session,'MD-01',*args,'--out',revised)
            assert not revised.exists()
        cli(0,'review',session,'MD-01','reject','--reason','grip slip','--note','operator log','--out',revised)
        assert old==session.read_bytes()
        assert '峰值' in cli(0,'inspect',revised,'MD-01','--samples')
        folder=w/'export';cli(0,'export',revised,folder)
        cli(2,'export',revised,folder)
        replay=w/'rerun';cli(0,'export',folder/'session.json',replay)
        assert {f.name:f.read_bytes() for f in folder.iterdir()}=={f.name:f.read_bytes() for f in replay.iterdir()}
        env=json.loads(revised.read_text());env['document']['batch']='edited'
        (w/'bad.json').write_text(json.dumps(env))
        assert '校验失败' in cli(2,'inspect',w/'bad.json')
    print('PASS CLI 非法输入→更正重导，裁决回退，文件保护，篡改检出，五件导出复开逐字节一致')
def test_abnormal():
    with tempfile.TemporaryDirectory() as t:
        w=Path(t)
        inp=ROOT/'examples/mixed'
        s=w/'batch.json'
        cli(0,'import',inp,'--batch','mixed challenge','--out',s)
        original=read_session(s)
        assert '样点 8 位移回退' in cli(0,'inspect',s,'MD-01','--samples')
        assert '全零' in cli(0,'inspect',s,'MD-02','--samples')
        cli(0,'export',s,w/'pending')
        initial=list(csv.DictReader((w/'pending'/'specimens.csv').open()))
        assert [r['calculation'] for r in initial] == ['unavailable','unavailable','available']
        assert initial[0]['peak_load']==initial[1]['peak_load']==''
        cli(2,'review',s,'MD-02','accept','--note','wrong action','--out',w/'bad.json')
        assert not (w/'bad.json').exists()
        cli(0,'review',w/'pending'/'session.json','MD-01','accept','--end-search','7','--fracture','7','--note','operator log','--out',w/'fixed.json')
        cli(0,'review',w/'fixed.json','MD-02','reject','--reason','zero channel','--note','operator log','--out',w/'retest.json')
        cli(0,'review',w/'retest.json','CD-01','accept','--note','preload','--start','2','--out',w/'final.json')
        cli(0,'export',w/'final.json',w/'report')
        final=read_session(w/'report'/'session.json')
        assert len(final['history'])==3
        for ident in original['members']:
            assert original['members'][ident]['points']==final['members'][ident]['points']
        fixed=result(final['members']['MD-01']);close(fixed['work_J'],.045);close(fixed['peak_load'],30)
        assert (fixed['peak_sample'],fixed['break_sample'],fixed['search_end'])==(4,7,7)
        unavailable=result(final['members']['MD-02'])
        assert all(unavailable[k] is None for k in ('work_J','peak_load',*METRICS))
        assert '窗口外保留 2 点' in fixed['diagnostic']
        assert [(g['population'],g['n']) for g in groups(final) if g['direction']=='MD' and g['metric']=='strength_kN_m']==[('all',1),('accepted',1)]
        rows=list(csv.DictReader((w/'report'/'retests.csv').open()))
        assert len(rows)==1 and rows[0]['id']=='MD-02' and rows[0]['reason']=='zero channel'
        cli(0,'export',w/'report'/'session.json',w/'again')
        assert all(f.read_bytes()==(w/'again'/f.name).read_bytes() for f in (w/'report').iterdir())
        degenerate=w/'degenerate';shutil.copytree(inp,degenerate)
        (degenerate/'curves.csv').write_text('id,extension,load\nMD-01,0,0\nMD-02,3,8\nMD-02,3,8\n')
        cli(0,'import',degenerate,'--batch','partial','--out',w/'partial.json')
        cli(0,'export',w/'partial.json',w/'partial')
        print('PASS 复位再上载与全零力同批导入，逐条提示/改窗/剔除，保留原九点与五点、有效 n 及复开一致；全空/定点记录可导出')
if __name__=='__main__':
    test_math();test_report();test_cli();test_abnormal()
