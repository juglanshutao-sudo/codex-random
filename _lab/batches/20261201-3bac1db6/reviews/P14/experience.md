# P14 Sheet Ohms 独立使用评审

独立代理 `/root/engineering`，未参与实现。在 Linux x86_64、CPython 3.12.14 上使用 `git archive 828de918efbddf094ed85e8a78c4c9fe55ed9947` 的私有副本，检查原始数据入口、极性、接线折回、诊断、求根和论文来源。2026-12-02 通过，最终复验提交为 `642d6d48a12a38c760fe997b9e8ae3129cdceb4b`。

## 样例与独立记录

```sh
python3 -B -m unittest discover -s tests -v
python3 -B sheet_ohms.py examples/asymmetric.csv --json
python3 -B sheet_ohms.py examples/reciprocity-review.csv --json
python3 -B sheet_ohms.py examples/repeat-review.csv --json
python3 -B -m evidence.foil_comparison
python3 -B sheet_ohms.py foil-10deg.csv --order North East South West --json
```

12 项测试通过。asymmetric 的新报告与保存的 JSON 逐字段相等，100.00000000000000 Ω/□，返回 0。后两个诊断例均返回 1，分别指出 A 方向互易差超限，以及 br1 原始反转差和 A 直接接线重复差超限。重新运行 foil_comparison 的输出与证据 CSV 逐行一致。

另选论文表 2 中项目未随附的 10° 行，记录的 R₂、R₁ 为 3.786、0.027 mΩ。用这两个数构造下列新的**合成**原始双极测量，不把合成电压归于原作者。每行正反电流绝对值不同，四行分别采用原接线、激励反接、测压反接和两对同时反接。交换了列次、记录次序及周边标签。以下文本即可作为上条命令的 foil-10deg.csv。

```csv
v_neg_V,i_neg_A,v_pos_V,i_pos_A,lo,hi,sink,source,pair
-0.000002424,-0.09,0.000001896,0.07,North,West,East,South,d2
0.000170353,-0.045,-0.000378617,0.10,East,North,West,South,r1
0.000001880,-0.07,-0.000003520,0.13,East,South,West,North,r2
-0.000208207,-0.055,0.000302903,0.08,South,West,East,North,d1
```

A、B 方向得 0.003786、0.000027 Ω，互易差均为 0。d1、r1、d2、r2 四行的截距分别恢复为 +23、−17、−6、+10 nV。旋转周边标签为 East South West North 后两方向互换，方阻相同。移除 d1 后退出 2，错误列出缺少的具体接线。

## 独立方程与论文核对

另在 Rs 坐标用 Newton 法求 `f(s)=exp(-πa/s)+exp(-πb/s)-1` 的根，导数为 `π(a exp(-πa/s)+b exp(-πb/s))/s²`，初值为 `π(a+b)/(2 ln 2)`。完全独立于项目的比值变换、Decimal 二分和泰勒补量。下列中等比值用 binary64 足以核对所列有效位数。直接查阅表 2 的 R₂、R₁ 和 Rₛ 列，单位统一为 mΩ。表中方阻差以论文中心值为分母。[Oliveira 等，表 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC7532437/#Tab2)

| 触点角 | R₂ / R₁ (mΩ) | 本次求根 (mΩ/□) | 论文 Rₛ (mΩ/□) | 差 |
|---|---|---:|---:|---:|
| 5° | 5.349 / 0.0058 | 3.241565 | 3.243 | −0.0443% |
| 20° | 2.217 / 0.1255 | 3.222406 | 3.220 | +0.0747% |
| 45° | 0.718 / 0.699 | 3.210977 | 3.210 | +0.0304% |
| 10°，独立选行 | 3.786 / 0.027 | 3.250594 | 3.237 | +0.4200% |

新 CSV 的程序值为 0.0032505938653738305 Ω/□，独立求根值为 0.0032505938653738307 Ω/□。新增一行表明随附三行的差值范围不能直接外推到剩余角度。原表给出有舍入和测量不确定度的方向电阻，四对原始电流电压为本评审核验接线和极性的合成数据。未接仪器或验证样品。Berkeley 教学任务和 NIST 极性互易检查能支持项目面向教学归算的工作流；恒定零偏、稳态线性、满足 van der Pauw 几何条件均需实验者判断。[Berkeley 实验手册](https://experimentationlab.berkeley.edu/assets/pdf/manuals/SHE.pdf#page=10) · [NIST 测量说明](https://www.nist.gov/pml/nanoscale-device-characterization-division/popular-links/hall-effect/resistivity-and-hall)

## 文献入口修正

首轮发现 REFERENCES.md 条目 2 指向 Berkeley 实验室旧站路径，直接打开返回 HTTP 404，妨碍读者复查需求与测量接线。已通知 P14 负责人更新为学校现行手册入口。复验 `git diff --stat 828de918efbddf094ed85e8a78c4c9fe55ed9947 642d6d48a12a38c760fe997b9e8ae3129cdceb4b -- sheet-ohms--3bac--p14`，仅 REFERENCES.md 一行改变。由学校手册目录再次打开新 PDF，确认 19 页，§8.2 起于第 10 页，图 13 给出四触点实验几何。文献问题关闭，代码与数值证据在最终提交相同。
