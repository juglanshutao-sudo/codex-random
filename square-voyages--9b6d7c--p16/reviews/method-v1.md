# P16 方法与实现独立初评

批次 `create_batch 20261202-9b6d7c`，评审任务 `/root/review_method`，非 Dot。冻结提交 `1cf82a43e4ae43cc4bc8b6ddd03d7dfecf546634`。Linux x86_64 6.18.64，Python 3.12.14。按 `git ls-tree -r` 的路径及 blob 哈希逐个用 `git hash-object` 核实后复制到独立临时目录。以下命令从项目副本执行。 项目树 `541acd10a92f7d3b2f64b23424fb602533f54c61`。

## 入口与正常证据

先查看桌面、小屏截图。当前红箭头与完整轨道的细线清楚区分，首返时间与方格序列并列；小屏以分数显示抵达时刻。随后在隔离副本启动 `python -B voyage.py --serve 0`，实际执行 `python -B tests/browser.py <分配的本机URL> review-shots`。Chromium 156.0.8078.79 通过预设切换、逐段、拓扑展开、错误排列、键盘、下载顶点证书和重开。

```sh
python -B tests/test_solver.py
python -B tests/v0.py > rebuilt-v0.json
cmp rebuilt-v0.json evidence/v0.json
python -B tests/experiment.py > rebuilt.csv
cmp rebuilt.csv evidence/experiment.csv
```

5 项测试通过，包含 n≤3 的置换对和最大输入；V0 与 450 行研究表复跑均逐字节相同。两种算法共享同一输入，用全局格线相交和局部步进得到同一轨道。仅 390 个闭返样本参与基环面时间比较，其中 117 行相等、273 行提前，60 次顶点首触单列。这种基线分母与问题相符。

## 独立检验及验证器遗漏

对 450 次实验重新从起始格、起始有理坐标与 t=0 验证每条导出航段。逐段要求 t₀ 等于前一 t₁、from 等于上一步平移后的点，且 to−from=(t₁−t₀)(dx,dy)。由 h、v 或其逆映射独立核对 next_sheet 及贴边后的新坐标；终止类型、顶点所在格、顶层 time 与独立歩进的末时刻逐项核对。2997 段均正确。另将每组速度同时乘 2，450 次的词与终止类型均保持，首触或首返时间恰好减半。

作者的实验生成器在普通模式下只把 t₁、sheet、edge、to 投影给 walker 比较。它还把顶层 time 与 walked_time 并列写入表，却没有实际核对这两列。所以对正常冻结结果，额外复验通过；若将来导出代码使用户看到错误时间或错误目的格，自动重建仍可成功。独立执行以下故障注入：

```sh
python -B - <<'PY' > corrupt.csv
import runpy, sys
from src import voyages
sys.path.insert(0, 'tests')
original = voyages.solve
def faulty(data):
    result = original(data)
    result['time'] = '0'
    for leg in result['segments']:
        leg['from'] = ['0','0']
        leg['next_sheet'] = None
    return result
voyages.solve = faulty
runpy.run_path('tests/experiment.py', run_name='__main__')
PY
```

实际进程返回 0 并写出 450 行，所有 word_time 均为 0，所有 walked_time 均为正；错误的目的格和航段起点也均未触发检查。预期是在首个错误证书处报告字段和输入并停止成功回执。建议至少把顶层 time 与 kind、航段 continuity、贴合后的目的格、位置与可复算的终止状态加入验证，并覆盖这个故障注入。结论限于精确整数速度、内部有理点和首次碰标记顶点即停的约定。
