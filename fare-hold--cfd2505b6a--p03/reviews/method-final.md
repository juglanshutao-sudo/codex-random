# 最终方法评审 B · P03

任务 20261202-cfd2505b6a。项目 `fare-hold--cfd2505b6a--p03`，冻结 V3 `3fb461ed76acdac0e75baaeab48789a8ce2e1f49`。独立评审者 research_method，未参与实现。从指定 Git 树提取项目文件，在临时目录复验。Linux x86_64、Python 3.12.14；数值库版本为 NumPy 2.3.5、SciPy 1.17.0。

## 决胜敏感性与最小最大后悔值通过

重跑 378 组形状及 441 组信号的两张 CSV 和汇总，与冻结文件逐字节一致。平手取大使正形状损失从 132 降至 128，实收改变 6 行；信号净收入严格为负的扫描点从 216 降至 192。V1 的决胜敏感性已交代。42 个鲁棒网格与冻结 robust_grid.csv 逐字节一致，混合策略有 24 次严格改善，用所有保护量作策略单纯形的 LP 对照得到最大绝对差 8.88×10⁻¹⁶。

自造容量 6、L=3、H=10，需求分别确定为 1、6、4 的三个世界。1≤q≤6 时首两世界的损失为 3(q−1) 与 7(6−q)，相等于 q=9/2。各情景的损失对 q 为凸函数，对同一期望保护量，邻接整数间线性插值可实现最低期望损失。4、5 各半的最坏损失为 21/2，第三个世界仅损失 3/2。纯策略选 5，最坏损失 12。改变名义权重令名义最优保护量从 6 转成 1，最小最大策略与见证仍与手算一致。通过范围是情景有限、需求不转购且允许在需求实现前独立随机化的单航段模型。

## 复验命令与自制输入

从该冻结版本的项目根目录执行。

```sh
python experiment.py --out /tmp/p03-method-replay
python robust_study.py --out /tmp/p03-method-replay/robust.csv --lp
python robust.py cases/uncertain.json
python - <<'PY'
from robust import minimax,read_family
from fractions import Fraction as F
for weights in [[1,1,1],[9,1,1],[1,9,1]]:
 inp=dict(capacity=6,low=3,high=10,worlds=[dict(name=str(d),nominal_weight=w,demand={str(d):1}) for d,w in zip((1,6,4),weights)])
 r=minimax(read_family(inp));m=r['mixed']
 assert (r['pure_holds'],r['pure_worst'],m['lower'],m['upper'],m['probability_upper'],m['worst'])==([5],12,4,5,F(1,2),F(21,2))
 assert m['losses']=={'1':F(21,2),'6':F(21,2),'4':F(3,2)}
 print(weights,r['nominal']['lower'],str(r['nominal']['worst']),str(m['worst']))
PY
```
