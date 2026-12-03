# P03 最终独立评审 · 极小风险与缺陷排列

**通过。** 在合成部件、完美 OR 检查、固定单批和轮次分开的假设下，选组翻转、精确极小风险和排列反例均得到复验。

独立评审 A，未参加实现。本轮固定提交 `205a1328ba2c4fd500931e969853110ac04c05fa`，项目树 `fe2f8a8f77c0536d448e0c72b038f6b1f4b38703`。以 `git archive fe2f8a8f77c0536d448e0c72b038f6b1f4b38703` 解包，在该副本的项目根目录运行下述命令。V2 与 V3 共享本次冻结提交，阶段证据由该树内的前后样例与复算结果给出。

V1 原审已从全部 4,096 个 48 位掩码复演两种组长，k=4 和 6 的超限计数为 165 和 547。本版本依然保留独立批次和共同批次缺陷率的原始表，并另有可从掩码启动的入口。`python -B verify.py` 运行 11 项通过。`python -B plates.py examples/spatial.json --batches examples/spatial.csv --output replay.json` 输出与已提交 `evidence/spatial-results.json` 经 `cmp` 完全一致。

```sh
python -B plates.py examples/rare.json
python -B plates.py examples/rare-zero.json
python -B - <<'PY'
import csv,collections,math,decimal
series=collections.defaultdict(list)
for r in csv.DictReader(open('examples/spatial.csv')):
    b=f"{int(r['defect_mask_hex'],16):048b}"
    series[r['series']].append(6*sum('1' in b[i:i+6] for i in range(0,48,6)))
print({s:sum(i>12 for i in a) for s,a in series.items()})
print(math.comb(8,3)*6**3/math.comb(48,3))
p=decimal.Decimal('.000001')
print((1-(1-p)**2)**256)
PY
```

V2 在 512 件、组长 2 时，要超过 510 个复测孔，必须 256 组全部被触发；独立手算结果为 1.15777268794717269×10⁻¹⁴⁵⁹。CLI 百分比为 1.1577727×10⁻¹⁴⁵⁷%，零概率限制排除该方案。改用 512 孔则概率为精确零，限制允许该方案。

V3 的相邻与间隔缺陷系列各有 48 个合成平移样本，都含三处缺陷。直接分块重算超限数分别为 0 和 48。均匀重排的概率须选三个不同的完整组，各选一个位置，精确计数比为 C(8,3)6³/C(48,3)=0.6993524514338575。若每件独立且缺陷概率 3/48，缺陷总数会变化，第三种假设给出 0.5013667。两个样本系列有意构造，0/48 与 48/48 对现场下一批均无概率保证。该反例明确指出仅知道边际缺陷率时无法确定超板风险。

Dorfman 已给出按测试数选择分组，2026 年 Scientific African 定理 1 已给出固定批量的容量尾部。实际增量是两轮整板取整、缺陷数条件下的精确重排和可从原始顺序核对的规划器。实际设备的相关缺陷、检测误差和跨批共板仍需独立观测。V3 没有把合成排列称作现场实测。[Dorfman 原文](https://webpages.tuni.fi/uta_statistics/liski-arkisto/mtt-perusteet10/mttp-kurssi10/Materiaalia/Dorfman-Ann1943.pdf) · [Scientific African 定理 1](https://www.sciencedirect.com/science/article/pii/S2468227626003145/pdf#page=5) · [含检测错误的分组研究](https://www.stat.cmu.edu/technometrics/70-79/VOL-14-01/v1401113.pdf)
