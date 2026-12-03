"""Reproduce both reports via the real CLI in a fresh directory."""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def run(*args):
    subprocess.run([sys.executable,'-B',str(ROOT/'strip.py'),*map(str,args)],check=True,cwd=ROOT)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    target=p.parse_args().output.resolve()
    target.mkdir(exist_ok=False,parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        w=Path(tmp)
        for case,title in [('bench','解析台架 · 异常试条复核'),('published','回收纸板 · 发表曲线复核'),('mixed','异常批次 · 复位上载与零载通道')]:
            session=w/(case+'.json')
            run('import',ROOT/'examples'/case,'--batch',title,'--out',session)
            entries=[
                ('MD-01','accept','--fracture','7','--note','依据模拟观察记录，第 7 点断裂。'),
                ('MD-02','reject','--reason','模拟观察到夹口断裂','--note','纳入重测清单，保留原记录。'),
                ('CD-01','accept','--start','2','--note','第 2 点进入计量区间；保留 1 N 预载。')
            ] if case=='bench' else [
                (ident,'accept','--note','以发表图线为对象检查面积；断裂时刻、夹距未知。')
                for ident in ('Fig4-MD','Fig4-CD')]
            if case=='mixed':
                run('inspect',session,'MD-01','--samples')
                run('inspect',session,'MD-02','--samples')
                entries=[
                    ('MD-01','accept','--end-search','7','--fracture','7','--note','依据模拟断裂观察选用首次加载，保留样点 8、9 的复位和再加载。'),
                    ('MD-02','reject','--reason','载荷通道无响应','--note','现场记录显示夹头运行，检查载荷通道后重测。'),
                    ('CD-01','accept','--start','2','--note','依据模拟预载记录从 1 N 起算。')]
            for i,args in enumerate(entries):
                next_session=w/f'{case}-{i}.json'
                run('review',session,*args,'--out',next_session)
                session=next_session
            run('export',session,target/case)
            run('inspect',target/case/'session.json')
            reopened=w/(case+'reopened')
            run('export',target/case/'session.json',reopened)
            for f in reopened.iterdir():
                if f.read_bytes()!=(target/case/f.name).read_bytes():
                    raise RuntimeError('复开后输出不一致：'+f.name)
            print(case,'五项导出制品复开后一致')
if __name__=='__main__':
    main()
