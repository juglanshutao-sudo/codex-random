# 方法与实现独立评审 · V1

评审人 `/root/review_method`，后续负责人 `/root/p04`。审查对象为 `0171a35`，核对的 `aisle.py` SHA-256 为 `8eb098c64a30d367197291cea667523ce368a8ab8c991a8f558deffdd24f375c`，`experiment.py` 为 `d1dea8a6bdef385db8349c1e700294cb04b39bcd164602e0308eef3216dc2026`。Python 3.12.14。以下命令在项目目录执行。

```sh
python -B -m unittest -v
python -B experiment.py /tmp/p04-method-reproduction
```

四项测试通过。120 例全部复产，十二点订单从最近邻到 2-opt 平均改善 7.6165093977981355 个百分点，两端横道有 6/20 例局部搜索未达到精确最优；最大 2-opt 超额仍发生在 ends / 8 / 212。重新计时的求解 CPU 中位数比为 1221.322773，原记录为 1219.925660。三方法对每个订单复用同一 BFS 距离闭包，十二点分母均为该输入的最短路程；预注册的 40 个四点小例又以全排列交叉核验。两张布局共享种子与订单且规模嵌套，因此不能将 120 例当作 120 个独立订单的抽样推断。

## M1 · 同一实体订单更换点的列举顺序会改变启发式解

预注册按输入序号解决最近邻等距选择。于是同一批需要经过的坐标，仅改变送入 CLI 的列举次序也会改变距离。下面保持地图和点集不动，重新求两个启发式，与 V1 原始账本逐例比较；精确最优仅依赖点集，沿用每例已经核验的最优步数。

```sh
python -B - <<'PY'
import json
from statistics import mean, median
from experiment import case
from aisle import Closure, Warehouse, nearest, two_opt
rows = [json.loads(line) for line in open('evidence/experiment/raw.jsonl')]
for label in ('original', 'reverse', 'xy'):
    changed = [0, 0]
    gains = []
    misses = 0
    sample = None
    for r in rows:
        obj = case(r['layout'], r['seed'], r['n'])
        if label == 'reverse':
            obj['picks'].reverse()
        if label == 'xy':
            obj['picks'].sort()
        d = Closure(Warehouse.parse(obj)).dist
        steps = []
        for i, (name, solve) in enumerate([('nearest', nearest), ('two-opt', two_opt)]):
            order, _ = solve(d)
            dist = sum(d[a][b] for a, b in zip(order, order[1:]))
            changed[i] += dist != r['routes'][name]['steps']
            steps.append(dist)
        if (r['layout'], r['n'], r['seed']) == ('middle', 8, 219):
            sample = steps[1]
        if r['n'] == 12:
            optimum = r['routes']['exact']['steps']
            gains.append(100 * (steps[0] - steps[1]) / optimum)
            misses += r['layout'] == 'ends' and steps[1] > optimum
    print(label, *changed, round(mean(gains), 6), misses, sample)
large = [r for r in rows if r['n'] == 12]
for add_build in (False, True):
    def times(method):
        return median(r['routes'][method]['median_cpu_ns']
                      + (r['build_cpu_ns'] if add_build else 0) for r in large)
    print('add_build', add_build, round(times('exact')/times('two-opt'), 6))
PY
```

| 输入顺序 | 最近邻距离改变 / 120 | 2-opt 距离改变 / 120 | 十二点平均改善 pp | 两端十二点未达最优 / 20 | middle / 8 / 219 的 2-opt 步数 |
|---|---:|---:|---:|---:|---:|
|原始|0|0|7.616509|6|60|
|逆序|46|28|6.334534|5|66|
|坐标升序|34|18|6.915646|5|66|

三个结论均经受住此处的平局顺序检验。建议增加一个点集与三种解顺序的见证，让运营用户判断其订单导出格式是否会影响路线；原输入顺序仍应单列为预注册主比较。

## M2 · 公用建图会显著改变使用者实际面对的计算比

同一命令最后两行输出 `add_build False 1219.92566` 与 `add_build True 16.168633`。十二点情景以原记录逐订单把一次 BFS 建图加回各法再求中位数，精确 / 两阶段启发式的 CPU 时间比从约 1220 降至 16.17。这个分子和分母仍未计入逐格展开、序列化及磁盘 I/O。H2 检验的是求解部分且超过 10 倍，在 V1 表述的范围内成立。建议在面向真实一次性运行的数字旁提供包含建图的已测对照，完整 CLI 成本须另计。

**V1 判定**　三项假设在给定仓型、样本及计时边界内获得支持。M1、M2 为有实测规模的适用限制，建议补充后独立复验。
