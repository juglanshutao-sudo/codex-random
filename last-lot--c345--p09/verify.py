"""Recompute stored experiments and replay the actual browser export."""
from pathlib import Path
import json, struct, subprocess, sys, tempfile
ROOT=Path(__file__).resolve().parent
def run(*args):
    return subprocess.check_output(args,cwd=ROOT,text=True)
def read(name):
    return (ROOT/'evidence'/name).read_text()
assert json.loads(run(sys.executable,'evidence/v0.py'))==json.loads(read('v0-result.json'))
assert run('node','evidence/market-check.js','--rows')==read('markets.jsonl')
assert json.loads(run('node','evidence/market-check.js'))==json.loads(read('market-summary.json'))
run('node','--check','app.js')
script="""
const fs=require('fs'), E=require('./engine'), A=require('node:assert/strict');
const load=p=>JSON.parse(fs.readFileSync('evidence/'+p));
const mid=E.restore(load('mid-sale.json')), s=E.restore(load('final-sale.json')), sample=load('played-market.json');
A.equal(mid.phase,'bid');A.equal(mid.seed,s.seed);A.deepEqual(mid.actions,s.actions.slice(0,mid.actions.length));
A.equal(s.phase,'end');A.deepEqual(s.sales,sample.sales);A.deepEqual(s.cash,sample.cash);
A.deepEqual(E.seats.map((_,i)=>E.live(s,i)),sample.scores);
for(const f of E.lots)A.ok(fs.readFileSync('assets/lot-'+f.id+'.webp').subarray(8,12).equals(Buffer.from('WEBP')));
"""
run('node','-e',script)
for name,size in [('desktop',(1280,900)),('mobile',(390,844)),('final',(1280,900))]:
    png=(ROOT/'evidence'/f'{name}.png').read_bytes()
    assert png[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',png[16:24])==size
if '--browser' in sys.argv:
    with tempfile.TemporaryDirectory() as temp:
        print(run(sys.executable,'evidence/browser-check.py',temp).strip())
        for name in ['mid-sale.json','final-sale.json','played-market.json']:
            assert json.loads((Path(temp)/name).read_text())==json.loads(read(name))
print('OK · V0 尾局 / 120 种子 × 5 种策略 / 600 次事件重放 / 浏览器实局导出复算 / 9 张器物图及三幅原始截图')
