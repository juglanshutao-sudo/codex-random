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

## V3 最终复验 · 2026-12-03

从 ad9b1395404a4a03af41403c2945056df1c8338b 用 git archive 取出干净源码。关键文件 SHA-256 为 lux.py ff6ed8fa89c4d67a98ff4da48b324a1937f1f5a18c3bc99048852cf2f65109e5、gallery_calendar.py 7915c7ee4d7b36c30c4a65937ae0d2cd50036f2d866c589d312df022d8f08143。运行 `python3 -B -m unittest -q`，11 项全部通过。重跑前节的独立命令行参考脚本，六段恒定 1 lux 在秋季回拨整点精确累积到 1，两端都在巴黎 02:00+01:00 触额，归属历史插值段。办公室 6 行积分、演示馆历史区间、断测和冲突行诊断均通过。

另从 CLI 使用空照度 CSV 和一个覆盖整段的未来陈列，设开放 1 lux、闭馆 0 lux，此时总剂量数值等于开馆小时。各测试以当地日历独立手算：

| 巴黎日期与周历 | 预期 | 实测 |
|---|---|---|
| 12 月 21–27 日，常规周一至周五 09–17 点，周四替换为 18–24 点，周五假日全闭 | 3×8+6=30 小时 | 30 lx·h |
| 3 月 29 日星期日开 00:00–24:00 | 春季跳时日 23 小时 | 23 lx·h |
| 10 月 25 日星期日开 00:00–24:00 | 秋季回拨日 25 小时 | 25 lx·h |
| 上述两日改以无偏移 02:30 开馆 | 不存在或有歧义，输入失败 | 两例退出码均为 2，报错指出日期、时刻及修复方式 |
| 10 月 25 日指定 02:30+02:00 至 02:30+01:00 | 实际开放 1 小时 | 1 lx·h |

另对 `examples/weekly.json`、`examples/rotation.json` 分别运行 `python3 -B lux.py PLAN examples/gallery.csv --json`，两种计划的 JSON 输出逐字节一致。最终独立复验通过。
