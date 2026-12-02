# P07 独立使用、剂量与日历审查

评审人 /root/p05 未参与该工具研发。被审初版 c150e82。运行环境 Python 3.12.14、Europe/Paris IANA 时区。原有 7 项测试通过。

## V1 实操与对照

分别对 examples/rotation.json、office-plan.json 及各自 CSV 运行 `python3 -B lux.py PLAN CSV --json`，重开 JSON 和源 CSV。将 6 个真实办公室照度按实际秒数独立作梯形积分得 35.38263888888889 lx·h，与账本吻合。现场示例使用合成藏品，Print 041 历史 [110,180]、闭馆 [10,10]、漏测 1 小时，最早 13:00、最晚 16:00，均与逐段积分相符。传感器数据用途、许可、时区假设单列可见，未测试实际博物馆现场。

在 Europe/Paris 回拨日，自 2026-10-25 00:00 UTC 至 01:00 UTC，每 10 分钟录入一次恒定 1 lux，门开放前半小时，后半小时关闭；此前剂量 0，预算 1 lx·h。结账点后另留一小时开放，预测上下界 [0,2]。独立参考期望是在结账点恰好触额、闭馆半小时为 0.5。V1 打印 below，历史 [0.9999999999999999,0.9999999999999999]，最早触额被归为预测且最迟为空。已向 p07 反馈。删除第 20 分钟读数，设最长间隔 11 分钟，即得到 1/3 小时断测与 [2/3,2] 历史剂量；V1 此项相符。同时间矛盾两条 CSV 记录返回退出码 2，报告第 3 行。

## V2 复验

同样的 6 个时间段和回拨边界，历史 [1,1]，状态 reached，最早最晚均为 2026-10-25T02:00:00+01:00，归属 interpolated 段。原来的触额缺陷关闭。断测、实测来源、演示预测、错误行和闭馆半小时维持正确。当前内建测试 8 项通过。下方脚本独立复跑这些现场观察。

```python
import csv,json,random,subprocess,sys
from datetime import datetime,timedelta,timezone
from fractions import Fraction as F
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT=Path(sys.argv[1]).resolve()
def call(plan, csv, raw=False):
 r=subprocess.run([sys.executable,"-B",str(ROOT/"lux.py"),str(plan),str(csv),"--json"],capture_output=True,text=True)
 if raw:return r
 assert not r.returncode,r.stderr
 return json.loads(r.stdout)['objects'][0]

office=call(ROOT/"examples/office-plan.json",ROOT/"examples/office-real.csv")
with open(ROOT/"examples/office-real.csv") as f: samples=[(datetime.fromisoformat(row['timestamp']),F(row['lux'])) for row in csv.DictReader(f)]
num=sum((b-a).total_seconds()*(v+w)/7200 for (a,v),(b,w) in zip(samples,samples[1:]))
assert abs(office['historical_lxh'][0]-num)<1e-10
print('office:',num)
g=call(ROOT/"examples/rotation.json",ROOT/"examples/gallery.csv")
assert g['historical_lxh']==[110,180] and g['historical_closed_lxh']==[10,10] and (g['earliest_crossing']['time'],g['latest_crossing']['time'])==('2026-12-01T13:00:00+01:00','2026-12-01T16:00:00+01:00')
print('gallery:',g['historical_lxh'],g['missing_hours'])
with TemporaryDirectory() as tmp:
 p=Path(tmp)/'plan.json';c=Path(tmp)/'log.csv'
 start=datetime(2026,10,25,0,tzinfo=timezone.utc)
 def ts(i):return (start+timedelta(minutes=i)).isoformat()
 plan={'timezone':'Europe/Paris','as_of':ts(60),'forecast_until':ts(120),'max_gap_minutes':11,'open_periods':[{'start':ts(0),'end':ts(30)},{'start':ts(60),'end':ts(120)}],'cases':{'C':{'gap_lux':{'open':[0,4],'closed':[0,2]},'forecast_lux':{'open':[0,2],'closed':[0,1]}}},'objects':[{'id':'X','prior_lxh':0,'budget_lxh':1,'placements':[{'case':'C','start':ts(0),'end':ts(120)}]}]}
 p.write_text(json.dumps(plan));c.write_text('case,timestamp,lux\n'+''.join(f'C,{ts(t)},1\n' for t in range(0,61,10)))
 g=call(p,c);print('fold exact budget:', g['historical_lxh'],g['status_at_cutoff'],g['earliest_crossing'],g['latest_crossing'])
 print('closed dose:',g['historical_closed_lxh'])
 # Remove 20 minutes sample => a 20-minute gap, split by opening/closing as applicable.
 c.write_text('case,timestamp,lux\n'+''.join(f'C,{ts(t)},1\n' for t in (0,10,30,40,50,60)))
 g=call(p,c); print('gap',g['historical_lxh'],g['missing_hours'])
 assert abs(g['missing_hours']-1/3)<1e-12
 c.write_text('case,timestamp,lux\n'+f'C,{ts(0)},1\nC,{ts(0)},2\n')
 r=call(p,c,True);print('invalid:',r.returncode,r.stderr.strip()); assert r.returncode==2
```
