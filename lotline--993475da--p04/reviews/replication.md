# 独立复现与反例评审

审查 P04 提交 `1a97304293c88599b398e2d320c6872906ed9a22`。日期为 2026-12-01，任务 ID 为 `/root/research_reproduce`。我逐一校验 Git 树中 23 个文件的 blob ID，将文件复制到新临时目录，使用 CPython 3.12.14 运行。下列路径均相对该快照的项目目录。

## 原始运行

```sh
mkdir output
python3 -m unittest -v
python3 lotline.py study --out output/study
diff -r evidence/study output/study
python3 lotline.py trace --servers 2 --input examples/four_baskets.csv > output/trace.csv
cmp evidence/trace.csv output/trace.csv
python3 lotline.py trace --law mixed --load .8 --servers 3 --seed 20261201 --rep 0 --count 4500 > output/replicate-0.csv
wc -l output/*.csv output/study/*.csv
sha256sum output/study/*
python examples/v0_probe.py > output/v0.csv
cmp output/v0.csv evidence/v0.csv
cp evidence/p95.png output/p95-reference.png
python figure.py
cmp output/p95-reference.png evidence/p95.png
```

在临时快照里重绘，V0 测试数据和 p95 图均逐字相等。重绘 PNG 的 SHA-256 是 `1be9befb36a6e42c5d1255a90a995d151c86dd502a791b80c37d667ff75443e4`。

8 项单元测试通过。研究目录中五个文件和手工四人轨迹均逐字相等。重复表含 432 行，有限观察窗表含 96 行。重复表 SHA-256 为 `6a6050c5410998eba20c623adb7693785a75b45944b16b6dacbc3a1fc07a1999`，汇总表为 `5d9c127a9bb0ec4e08c53ef6d02865d1782bef2da737db8cd194c222f278fba0`。得到主条件差 1.649 分钟、配对区间 1.555–1.748 分钟，支持冻结的 0.25 分钟门槛。

按原始顾客轨迹重算主条件第 0 轮，剔除前 1,500 人，对后 3,000 人取排序第 2,850 项。公共队 p95 为 6.1715121035254015 分钟，分列为 7.917042686678087 分钟，均值分别为 1.6304812576264174、2.0245003017370613，公共队比对照多等的顾客数为 919。五项与逐轮 CSV 相等。

## 适用范围 · 六名顾客可逆转整批 p95

我枚举 6 名同时到达、两台服务、工时取 1、3、6 分钟且平局抽签为零的输入，找出首个公共队整批 p95 更高的轨迹。工时依次为 3、1、1、3、3、1 分钟。

| 顾客序号 | 1 | 2 | 3 | 4 | 5 | 6 | 最近秩 p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 公共队等候 | 0 | 0 | 1 | 2 | 3 | 5 | 5 |
| 分列等候 | 0 | 0 | 3 | 1 | 4 | 4 | 4 |

分列减公共队为 −1 分钟。预设模型研究三台、泊松到达、固定观察长度和重复均值。这个构造改变服务器数、抵达方式和样本量，能排除“所有逐批 p95 必然同向”的外推，不推翻预设假设。**严重度为信息项**。现有方法文档准确限定了估计量。若要加入逐批保证，应先处理这个六人反例。

```sh
python - <<'PY'
import csv
from pathlib import Path
from statistics import fmean
Path('output/six.csv').write_text('arrival,work,tie\n'+''.join(f'0,{w},0\n' for w in (3,1,1,3,3,1)))
data=list(csv.DictReader(open('output/replicate-0.csv')))[1500:]
rep=next(r for r in csv.DictReader(open('output/study/replications.csv')) if r['law']=='mixed' and r['load']=='0.8' and r['rep']=='0')
for k in ('pool','shortest'):
    w=[float(r[k+'_wait']) for r in data]
    p95=sorted(w)[2849]
    assert p95==float(rep[k+'_p95']) and fmean(w)==float(rep[k+'_mean'])
    print(k,p95,fmean(w))
slower=sum(float(r['pool_wait'])>float(r['shortest_wait'])+1e-10 for r in data)
print('slower',slower,rep['pool_slower_count'])
assert slower == int(rep['pool_slower_count'])
PY
python lotline.py trace --servers 2 --input output/six.csv
```

## V3 独立复验

任务 `/root/research_reproduce` 于 2026-12-01 从提交 `85f76272fecda1495cafa9a23bfc8ad108576249` 的 38 个已核对 Git blob 的文件建立独立临时目录，用 CPython 3.12.14 运行以下命令。

```sh
mkdir output
python3 -m unittest -v
python3 lotline.py age-study --out output/age
diff -r evidence/age-study output/age
python3 lotline.py trace --input examples/elapsed.csv --servers 2 --law mixed --elapsed > output/elapsed.csv
cmp evidence/elapsed-trace.csv output/elapsed.csv
python3 lotline.py trace --input examples/six_baskets.csv --servers 2 --summary > output/six.json
cmp evidence/six-baskets.json output/six.json
python3 lotline.py study --out output/v1
diff -r evidence/study output/v1
cat output/six.json
sha256sum output/age/*
```

14 项测试通过。两套完整研究目录、三人等候轨迹和六人反例 JSON 均逐字重现。年龄信息实验 432 行重复数据的 SHA-256 为 `52c2e46ad711455bd6e768d70d0d1c47de52efeab7ccc72f984a8c526cc0bb42`。直接从这 432 行分别计算两个逐轮差值并在单元内取均值，全部 18 个对比与汇总表相等。固定工时和指数工时的控制合计比较 1,296,000 次开工，最大时差为零。

**结论**。混合篮子 80% 负荷下，分列可见已用时间时 p95 为 7.95150 分钟，可见人数时为 8.22293 分钟，差值的逐单元区间为 [0.13335, 0.41747]。92% 负荷区间为 [−0.00356, 0.51532]，覆盖零。新版在 CLI 内重现了 V1 的六人反例，公共队与分列 p95 分别为 5 与 4 分钟。复验支持文中明确界定的模拟结论。
