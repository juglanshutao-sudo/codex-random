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
const first=load('first-pass-v1.json'), findings=load('review-cases.json');
const open=E.restore(first), start=load('last-decision.json');
A.deepEqual(first.actions,['pass']);A.equal(first.seed,findings.seed);
const firstTrail=open.sales[0].trail.map((e,i)=>String(i+1).padStart(2,'0')+' '+E.seats[e.seat]+' '+(e.amount?'举牌 '+e.amount+' 枚':'退出本件'));
A.deepEqual(firstTrail,findings.importedV1FirstLot);A.equal(firstTrail.length,13);
A.equal(open.cash[1]+' 枚 → '+E.live(open,1).reserve+' 分',findings.cashConversion);
A.equal(E.restore(start).round,8);A.equal(E.restore(start).phase,'bid');
for(const cap of [8,23]){
  const branch=load('close-'+cap+'.json'), played=E.restore(branch);
  A.equal(branch.seed,start.seed);
  A.deepEqual(branch.actions.slice(0,start.actions.length),start.actions);
  A.equal(played.phase,'end');
  A.deepEqual({cash:played.cash,scores:E.seats.map((_,i)=>E.live(played,i).total),
    last:played.sales.at(-1),collection:played.items[0]},findings.finalCaps[cap]);
  A.deepEqual(findings.finalCaps[cap].scores,cap===8?[17,33,22]:[26,25,22]);
}
for(const f of E.lots)A.ok(fs.readFileSync('assets/lot-'+f.id+'.webp').subarray(8,12).equals(Buffer.from('WEBP')));
"""
run('node','-e',script)
for name,size in [('desktop',(1280,900)),('mobile',(390,844)),('final',(1280,900)),
                  ('replay-13',(1060,1160)),('final-decisive',(1280,900))]:
    png=(ROOT/'evidence'/f'{name}.png').read_bytes()
    assert png[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',png[16:24])==size
if '--browser' in sys.argv:
    with tempfile.TemporaryDirectory() as temp:
        print(run(sys.executable,'evidence/browser-check.py',temp).strip())
        for name in ['mid-sale.json','final-sale.json','played-market.json','last-decision.json',
                     'close-8.json','close-23.json','review-cases.json']:
            assert json.loads((Path(temp)/name).read_text())==json.loads(read(name))
print('OK · V0 尾局 / 120 种子 × 5 种策略 / 600 次事件重放 / 13 笔首拍与两种末拍结果 / 9 张器物图及五幅原始截图')
