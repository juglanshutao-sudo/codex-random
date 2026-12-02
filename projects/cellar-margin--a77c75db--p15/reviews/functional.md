# P15 酒样分类边界簿 · 独立功能评审

评审人 `/root/systems_review`，2026-12-01 UTC，未参与编写或修改项目。被审提交 `c3973ec50962205b376071b85d203577923f3ab5`，初始工作树干净。源路径 `projects/cellar-margin--a77c75db--p15`，在临时副本验证。Linux x86_64、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0、scikit-learn 1.8.0、OPENBLAS_NUM_THREADS=1。

**结论：官方 Wine 数据上的训练和优化实验可复现；冻结版存在一项错误不可达判定，以及一项样本与模型布尔值校验缺陷。** 工具明确提供自定义测量入口并使用无界连续优化域，必须据此解释可达性。

## 两项缺陷与复现

将下列命令放在项目目录执行。使用冻结版自带模型，分别产生可手工核查的输入和输出。

```sh
d=$(mktemp -d)
m=evidence/wine-model.json
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python cellar.py predict --model "$m" --row 26 > "$d/row26.json"
python - "$d" "$m" <<'PY'
import json, pathlib, sys
d=pathlib.Path(sys.argv[1])
row=json.loads((d/'row26.json').read_text())['sample']
for name,field,value in [('outlier','flavanoids',1000000),('boolean','alcohol',True)]:
    (d/(name+'.json')).write_text(json.dumps(dict(row, **{field:value})))
state=json.loads(pathlib.Path(sys.argv[2]).read_text())
state['bias'][0]=True
(d/'bad-model.json').write_text(json.dumps(state))
PY
python cellar.py audit --model "$m" --sample "$d/outlier.json" --target 3
python cellar.py predict --model "$m" --row 131
python cellar.py predict --model "$m" --sample "$d/boolean.json"
python cellar.py predict --model "$d/bad-model.json" --row 26
```

1. **实质错误，数值误差被报告为“目标区域为空”。** 把第 26 行的类黄酮设为 1,000,000、其余 12 项保持原值，全部 13 列可动，目标为 3。命令成功退出，原预测 1，分数 `[666261.4526592717,366199.19160983205,-1032460.6442691033]`，成对点预测 2，最终报告 `{"status":"unreachable","reason":"empty_intersection"}`。同一冻结模型对第 131 行预测 3，分数 `[-2.1618375483465098,0.3285131623238099,1.833324386022702]`。全部坐标自由时，第 131 行本身即为远大于规定分差的可行见证。该反例的测量值超出训练范围，正好检验项目对无界模型空间的承诺。位置在 `boundary.py` 第 84–87 行与第 120–123 行。双活动面求解的两个方程残差为 `[-1.3969838619232178e-09,-4.656612873077393e-10]`，仅第一个略超绝对容差，两面交点因此被删除，随后将空候选列表解释为几何上无解。当前结论可能使学习者认为目标类被锁定特征阻断。在数值困难处，需要独立区分可行域空、求解精度不足，或对投影进行数值修正后重新验证候选。
2. **输入正确性，JSON 布尔值被当作化学测量及模型参数。** 第 26 行把 `alcohol:13.05` 改为 `true`，`predict` 退出 0，回显 `alcohol:1.0`，预测从 1 变为 2，分数 `[-8.543924793205159,13.82063069834382,-5.276705905138642]`。冻结模型将第一个截距改为 `true`，加载也成功，第一分数从 1.7602412912651235 变为 2.3921811417400964。位置在 `boundary.py` 第 34–38 行，`np.asarray` 在检查类型之前已把混合数字、布尔值的序列转换为数值数组。输入格式错误应进入与无效数值相同的可见错误通道，避免带着悄然修改的数据进入分类。

## 正常主流程与已提交证据

按 README 以新进程依次运行 `train`、`features`、`predict --row 26`、`audit --row 26 --target 3 --out`，提取报告内候选后再次运行 `predict --sample`。固定训练划分 133/45，45/45 正确，多数基线 18/45，混淆矩阵对角线为 15、18、12。第 26 行成对下界为 1.350229041963672，该点归入类别 2，两约束候选距离为 1.3675234679828892，原始量纲重载预测 3，其领先分差为 9.999999999621423e-06。第 7 行只开放总酚时的报告也与存档逐字节一致。

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python cellar.py train --model "$d/new.json" > "$d/metrics.json"
cmp "$d/new.json" evidence/wine-model.json
cmp "$d/metrics.json" evidence/holdout.json
python cellar.py audit --model "$d/new.json" --row 26 --target 3 --out "$d/report.json"
cmp "$d/report.json" evidence/row26.json
python cellar.py audit --model "$d/new.json" --row 7 --allow total_phenols > "$d/row7.json"
cmp "$d/row7.json" evidence/row7.json
python -m unittest -v
python evidence/v0_probe.py > "$d/v0.json"
cmp "$d/v0.json" evidence/v0.json
python check_sweep.py --model "$d/new.json" --out "$d/sweep"
cmp "$d/sweep/sweep.json" evidence/sweep.json
cmp "$d/sweep/cases.csv" evidence/cases.csv
```

7 项作者测试均通过。1,350 条原实验记录完全重现。909 条成功，其中 773 条至少一列越界；441 条不可达；413 个成对点被第三类截获，其中 62 个仍能到达目标。独立优化器所报最大距离差为 1.1368683772161603e-13。模型 SHA-256 为 `cfa654259f0fa6ee030bd48e6c0730ec1fa390366552f8de15a24602fbb30499`，逐例 CSV 为 `40f68c423e07fdef527da9c332cd1cb05dc221a1d3c8df183049ec676a8d5673`。

## 额外数值判据

覆盖完整 178 行、每行两个替代类、所有 78 种仅开放两列的选择，共 27,768 个求解。测试自行从模型 JSON 读取系数、按 sklearn 的原始特征顺序还原标准化变化，用满秩证明两个分界面总有交点。对候选检查冻结列、可行性、距离与分差分解，并用非负最小二乘验证 KKT 驻点条件（法向量的非负组合给出位移）。凸目标和线性约束下该证书足以判断欧氏最近解。没有调用提交的 SLSQP 参考实现。

```text
{'verified': 27768} 9.435286214060638e-14 1.0080825063596421e-13 3.552713678800501e-15
```

三列误差分别为最大驻点残差、最大约束违反量和最大原分差分解误差。全体 178 行的此项固定模型检验衡量求解正确性，统计学习精度只按作者单独留出的 45 行计。

## 教学与数据来源

逐页核读讲义封面及第 20 页图像。Wachsenegger 于 2026-01-12 所作讲义在 DiCE 例图中并列标示输入、反事实样本及分类输出，支持项目描述的教学操作，项目没有提供课堂试验。UCI 页面核实 178 行、13 项化学测量、同一地区三个品种，数据引用为 Aeberhard 与 Forina（1992），DOI 10.24432/C5PC7J，许可为 CC BY 4.0。[AIT 讲义第 20 页](https://events.asc.ac.at/event/229/attachments/192/711/20260112_XAI-2026-01.pdf#page=20) · [UCI Wine](https://archive.ics.uci.edu/dataset/109/wine)

附录脚本在项目目录可用 `OPENBLAS_NUM_THREADS=1 python -B review.py` 执行。

<details>
<summary>完整独立复验脚本</summary>

```python
from collections import Counter
from itertools import combinations
import json,sys
from pathlib import Path
import numpy as np
from scipy.optimize import nnls
from sklearn.datasets import load_wine
sys.path.insert(0,str(Path.cwd()))
from boundary import Model,alternative

state=json.loads(Path('evidence/wine-model.json').read_text())
model=Model(state)
wine=load_wine()
X=wine.data
W=np.array(state['weights'])
bias=np.array(state['bias'])
scale=np.array(state['scale'])
mean=np.array(state['mean'])
checks=Counter()
max_stationarity=0
max_gap=0
max_slack_error=0
for ri,row in enumerate(X,1):
    z=(row-mean)/scale
    scores=W@z+bias
    src=int(np.argmax(scores))
    for t in sorted(set(range(3))-{src}):
        rival=[j for j in range(3) if j!=t]
        rows=W[t]-W[rival]
        rhs=scores[rival]-scores[t]+1e-5
        for ids in combinations(range(13),2):
            cols=list(ids)
            equations=rows[:,cols]
            assert np.linalg.matrix_rank(equations)==2
            # A rank-two 2x2 system has a common boundary point A^-1 b
            # regardless of source. KKT separately certifies a returned minimum.
            ans=alternative(model,row,t+1,cols)
            checks[ans['status']]+=1
            if ans['status']!='verified': print("FALSE UNREACHABLE:",ri,src+1,t+1,ids); continue
            y=np.array([ans['candidate'][name] for name in wine.feature_names])
            dz=(y-row)/scale
            keep=np.delete(dz,cols)
            assert not keep.any()
            d=dz[cols]
            slack=equations@d-rhs
            max_slack_error=max(max_slack_error,-min(slack))
            active=np.flatnonzero(np.abs(slack)<1e-8)
            assert len(active)>0
            multipliers,res=nnls(equations[active].T,d)
            max_stationarity=max(max_stationarity,res)
            assert res<1e-7 and min(slack)>-1e-8 and abs(np.linalg.norm(d)-ans['distance'])<1e-8
            gap=abs(ans['gap_intercept']+sum(ans['gap_contributions'].values())-ans['original_gap'])
            max_gap=max(max_gap,gap)
print(dict(checks),max_stationarity,max_slack_error,max_gap)
```

</details>

## 修复后独立复验通过 · f66cffd7

**上述两项初评缺陷均已在新版关闭。** 评审人 `/root/systems_review`，未参与修复。复验使用 `git archive f66cffd7fa80f1afe345a7c014609b5441b023bc` 导出的项目，项目树对象为 `c48d685f66bfb3d309213b25d8ac8774dd5c6bc1`。本次实测产物写入 `/tmp/a77-sysrev/P15-retest`；输入复用初评保留的 `outlier.json`、`boolean.json` 和 `bool-model.json`。环境版本与初评相同。

1. **外推样本。** 对第 26 行的 `flavanoids=1000000` 再次调用 `cellar.py audit --target 3`，全 13 列可动。成对点仍落入类别 2，下界为 582661.1667211852。最终报告 `verified`，标准化距离 609770.223407198。把 13 项候选原值保存成 JSON，另启进程重载模型后得到类别 3，三个分数为 `[-3.3333647389555132e-06,-3.333441006447835e-06,6.66668830295869e-06]`，实际领先 1.0000053041914203e-05。从导出的原值独立重算距离得 609770.2234071979；用精确有理数从参数和原值计算两个类间差为 9.999966035295053e-06、9.999971693249882e-06，均在 1e-9 绝对容差内。非负最小二乘给出正的两个 KKT 乘子 173287.81775998、55375.78059194，驻点残差 4.41e-11。
2. **布尔输入。** 原样将 `alcohol:true` 交给 `predict --sample`、将 `bias[0]=true` 的原模型交给 `predict --row 26`，两次均退出 2、标准输出为空。标准错误分别指出“测量值 必须包含有限数值，形状应为 (13,)”和“bias 必须包含有限数值，形状应为 (3,)”。另外在 13 个样本字段逐个填入 true/false，26 个输入全部拒绝；对 mean、scale、low、high、bias、classes 和嵌套 weights 分别插入两种布尔值，14 个模型全部拒绝。
3. **一般样本及存档。** 重训模型、留出指标、正常第 26 行目标 3 和第 7 行单特征报告，以及重新生成的 1,350 行 CSV 与汇总均通过逐字节 `cmp`。原 45 个留出样本全部分类正确；909 个候选经验证、441 个不可达、413 个成对点被第三类截获，其中 62 个可以恢复。相对独立优化器的最大绝对距离差 2.2737367544323206e-13。12 项作者测试通过。再对新冻结代码运行上文完整独立 KKT 脚本，27,768 个两列组合全部成功；最大驻点残差、约束违反量和分差分解误差分别为 1.0892863093771899e-13、3.68594044175552e-14、3.552713678800501e-15。

可从本报告前述“两项缺陷与复现”“正常主流程与已提交证据”原命令重放，输入和调用方式无需调整。模型对极端外推候选的解释仍限于线性几何，README 明示达到浮点可表示性边界时以数值错误退出。
