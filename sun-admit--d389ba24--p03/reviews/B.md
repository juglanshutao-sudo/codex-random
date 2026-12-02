# sun-admit · 独立评审 B

被审版本为批次 20261201-d389ba24 的冻结提交 `74822316803e9bf0807d4fc2195f5d47863d6798`。评审者 /root/review_b 未参与实现。以下命令在项目目录下执行，采用 Linux、CPython 3.12.14；证据和试验产物分别在 evidence 与独立临时目录。项目顶层 Python 文件按名排序、串联文件名、NUL 与原始内容后的 SHA-256 为 `022fce1c51f2883f617f5bac389beb1112c97a5ae7414753601715ad09083efd`。

## 主实验与方法审计

`make_trace` 将天气与到达使用不同随机流。校准固定阈值使用独立的云影种子 0–7，测试用 100–123；每个种子三策略收到同一份轨迹。自适应决策读取前 30 分钟实收数据（含当前分钟），时钟和当前电量，无读取未来路径。固定策略按容量选参，其训练目标是停机比例加任务拒绝比例，主假设只比较预算与贪心；跨情形的固定策略不等同每种天气单独校准。Boulder 的 24 个种子共用一段全天观测，不能作为 24 个独立天气日。

运行 `python -B -m unittest -v`（5/5）和 `python -B study.py --out /tmp/b-p03`。复算的 calibration、runs、paired 三张 CSV 与原件逐字节相同。864 个策略运行，选中固定比例依次为 0.8、0.8、0.4。主条件预算减贪心：停机 −2597.58333 分钟，服务率 −3.22632 个百分点。24 对分别都减少停机也都减少服务。相对已校准固定策略则增加停机 221.75 分钟并增加服务率 6.09622 点。主假设的限定结论成立。

## 机制归因与反例

将天气统计固定为恰好等于待机成本，使裕度恒为零，保留所有时钟逻辑、输入和实收能量。主条件完整预算和纯时钟的平均停机为 254.58333 与 258.95833 分钟，服务率为 43.58948% 与 43.59464%。主实验数千分钟的改善主要来自日时算法，这组数据仅支持天气裕度的很小额外贡献。建议将时钟消融补入表格，并标明对其它容量、天气、昼长的适用范围。

```python
import sunadmit as s
from statistics import mean
original = s.reserve_target
for margin in (True, False):
    if not margin:
        s.reserve_target = lambda clock, hist, cap: original(clock, [s.IDLE], cap)
    runs = [s.simulate(s.make_trace('flicker', i), 'budget', 3600) for i in range(100,124)]
    print(mean(x['off_minutes'] for x in runs),
          mean(100*x['served']/x['requests'] for x in runs))
s.reserve_target = original
```

建议纳入 V2，并通过重算确认原主假设和消融说明。
