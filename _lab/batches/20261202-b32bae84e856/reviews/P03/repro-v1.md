# P03 独立复现与反例评审 · 第一轮

评审 C 从冻结提交 `9cc3d20bbbdddd8d12af172b06e40a76eff75e56` 的项目子树单独归档，在临时目录运行命令。本记录只评估该提交。实际运行环境为Linux 6.18.64 x86_64，Python 3.12.14，NumPy 2.3.5，SciPy 1.17.0，Matplotlib 3.10.8，Agg 后端，OPENBLAS_NUM_THREADS=1。依赖已安装。

```sh
project=retest-plates--b32bae--p03
review_dir=$(mktemp -d)
git archive --prefix="$project/" 9cc3d20bbbdddd8d12af172b06e40a76eff75e56:"$project" | tar -xf - -C "$review_dir"
cd "$review_dir/$project"
export MPLBACKEND=Agg OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="$review_dir/mpl"
```

## 重建、数值与图

复现脚本按 README 把文件写到 evidence/。为鉴别新输出，在临时副本内保留原归档，把 V0 脚本放入空 evidence/ 后开始。

```sh
mv evidence archive_evidence
mkdir evidence
cp archive_evidence/v0_probe.py evidence/
python -B evidence/v0_probe.py > evidence/v0.csv
python -B plates.py examples/reversal.json --output evidence/reversal.json > evidence/example-run.txt
python -B plates.py examples/agreement.json --output evidence/agreement.json
python -B experiment.py
python -B verify.py
python -B plot_study.py
```

6 项自测通过。新生成的 9 个数值、终端或图形文件均与原归档逐字节相同。48 件、缺陷率 3%、每板 12 孔时，k=6 的测试期望最低（16.01734 次），总板期望 1.908442 张；k=4 的总板期望最低（1.808533 张），测试期望 17.50595 次。k=4 和 k=6 的精确复测超板概率分别为 0.04017305 与 0.13552527。4,096 批的对应超限数为 165 和 547。96 件、2% 的对照两目标均取 k=8。实际打开重建的 1705×1085 图，左图标出 k=4 与 k=6 对应的不同板数，右图按每批总板数绘制离散概率，二到三张之间的线标明复测超载。SHA-256 为 `6ff0c74d3aad1390571dfcfbf7dcba5403a601d8f6ffc12d6eaafc871347b3db`。

## 独立压力条件：同一缺陷数和边际概率，不同空间排列

设 N=48、C=12、k=6，每批固定 3 件缺陷。将以下两种三点排列分别作全部 48 种循环平移，等概率取一种。这样每个位置严格有 3/48=6.25% 的缺陷概率。第 i 件在第 ⌊i/6⌋ 组，一组阳性即占 6 个复测孔。对照 CLI 以相同边际概率按独立元件模式计算。

```sh
python - <<'PY2'
import json
json.dump(dict(items=48,wells_per_plate=12,defect_probability='0.0625',group_sizes=[6]),
          open('../iid.json','w'))
from collections import Counter
for offsets in ((0,1,2),(0,16,32)):
    loads=[6*len({((s+t)%48)//6 for t in offsets}) for s in range(48)]
    print(Counter(loads),sum(x>12 for x in loads)/48,
          sum(1+(x+11)//12 for x in loads)/48)
PY2
python -B plates.py ../iid.json --output ../iid-report.json
```

| 机制 | 复测孔负载 | 超 12 孔概率 | 每批平均开板 |
|---|---|---:|---:|
| 相邻三件缺陷 | 32 次为 6 孔，16 次为 12 孔 | 0 | 2 |
| 等距三件缺陷 | 48 次均为 18 孔 | 1 | 3 |
| 软件的独立缺陷模型 | 由导出质量函数给出 | 0.5013666543 | 2.5341961172 |

边际概率、固定分组与板容量即可保持不变，位置依赖程度足以让真实超限率从 0 变为 1。严格不等号也得到核验，12 孔刚好占一张复测板。该结果支持作者对完美 OR、顺序分组及独立元件的适用边界，未发现协议内复算差异。
