# P04 独立评审 A · 管壁黏度修正

**判定：公开汇总数据的复算及结论通过。** 12 个几何布置均可追溯到论文，五次修正在三个小直径比数据点上改善中位绝对相对误差。五个强限域点均留有超过 100% 的误差。数值能用于检查装置及模型适用性，逐行偏差原因仍未确定。

审查版本为 V1，提交 `9cc3d20bbbdddd8d12af172b06e40a76eff75e56`。评审者为独立的文献与科学结论评审 A，未参加实现。初审时产品与任务书对该提交的只读差异为空，复验时逐一用 Git blob ID 核实临时副本的 18 个文件。命令从项目目录执行。

## 原文交叉核对

Tomida 与 Yokoyama 的 §4.2.1 给出终端下落条件及 Faxén 截断系数。Phetmatsri 等的表 4、5 列有 12 个 λ、k 和各自扩展不确定度；逐行对照 `data/phetmatsri_2013.csv` 的三列测量量及 λ，匹配，包括 0.41 和 0.90 两个偏离相邻趋势的点。原文实验本身已有 Haberman–Sayre 对照，故这里的贡献是可重复操作的第五阶近似误差比较、有限公差传播和额外短管案例，不能把实验中的异常点当作新的物理发现。原文第 142 页对参照液的文字存在歧义，项目正文已提示，检验使用论文发表的无量纲 k。[黏度计书章，第 103–104 页](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=914504#page=8) · [实验发表值，表 4、5](https://ejournals.swu.ac.th/index.php/sej/article/download/3620/3635/11896#page=13)

Ma 等 §II A/B 与 §III A 记录了 4.8 mm 球、8 mm 管、两种材料密度、104 mm 行程、790 s 与 K₀=0.0787，其五次壁面因子报告为 0.115。该参考从释放至管底，因此不能以小雷诺数证明全程匀速。项目将 K₀ 与同一计时换算为参照黏度，明确给出这一依赖关系。[Ma 等原论文](https://www.pure.ed.ac.uk/ws/files/8697591/High_throughput_viscosity_determinations.pdf#page=4)

## 数值复验与敏感性

核读 `falling_ball.py`、`reproduce.py`、`geometry_results.csv`、`summary.json` 和两个计时记录。若 F 为管中与无限域速度之比，k 为实测无校正黏度与参照之比，则估计与参照的比值是 Fk。几何反推时复用同一球径，`diameter_extrema` 在给定 D 下也检验 d²F(d/D) 的驻点，避免公差范围漏掉内部极值。

```sh
python -B test_physics.py
python -B run.py row 0.89
python -B run.py measure examples/ma_glycerol.json
python -B - <<'PY'
import csv,statistics
rows=list(csv.DictReader(open('data/phetmatsri_2013.csv')))
def F(z):
    return 1-2.10444*z+2.08877*z**3-.94813*z**5
for mode in ('printed','unrounded'):
    a=[(float(r['lambda']) if mode=='printed' else float(r['d_mm'])/float(r['D_mm']),float(r['k'])) for r in rows]
    for name,g in [('small',[(z,k) for z,k in a if z<=.31]),('strong',[(z,k) for z,k in a if z>=.8])]:
        print(mode,name,len(g),round(statistics.median(abs(100*(k-1)) for z,k in g),4),round(statistics.median(abs(100*(k*F(z)-1)) for z,k in g),4),sum(abs(k*F(z)-1)>1 for z,k in g))
PY
```

9 项原测试通过。原表 λ 分组输出 `small 3 63.5731 4.5890 0`、`strong 5 6224.8560 335.5046 5`。独立检查几何未舍入的组别，3.00/9.64≈0.31120，刚好超过 0.31，小组就只有 2 个，结果 `small 2 47.8454 3.6319 0`；强组为 `strong 5 6224.8560 334.7056 5`。两个定性判断保留，小组中位数需随横轴口径一起解释。

0.89 行独立显示观测速度比 0.00765607、五次因子 0.07012507、黏度相对误差 +815.9414%，输入误差矩形内的估计比范围 8.32005–9.93416。Ma 全行程输出 14.01657、1.60887、1.10310 Pa·s，分别对应无壁、五次壁面与 K₀ 标定，后两者相差 +45.8497%。它验证另一短管中单独用此项壁面修正的局限，不能将差异定量归因于端部。

**修正及复验标准。** 当前证据支持按表 4 印刷 λ 分组的限定叙述，无须阻断。建议在分组结果旁附上由表 1 几何重新分组的小组样本数及中位数，让读者看到临界点归类的影响。变更转录或分组规则时，重查两组输出、0.41/0.90 异常点、0.89 行的误差矩形以及 Ma 对照。
