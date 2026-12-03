# P04 方法终审

独立评审 /root/research_methods。冻结提交 `83cbc8ed3926575655a7626625d36f7067860526`。**通过**。注册后位置敏感性与原始留出反例分别给出。新增斜率约束下的一阶极值可由另一优化表示复核。

## 位置敏感性与极值

重跑初审脚本，在首段和次段分别得到 48/64、16/64 的关键期限绝对误差反转。上倾覆盖组 +100 bp 时，首段久期/关键期限盈余为 +15.1242/−35.9852 现值基点，次段为 +34.1768/−1.3470。两条曲线、四个可行菜单、八个非零幅度构成的配对数已经明确按确定性试验解释。

对 28 个可行策略重新计算加权中位数上界、达到上界的曲线、独立 HiGHS 线性规划与 50 位 Decimal 全价，验证 JSON 与冻结文件逐字节一致。最大线性规划差为 5.6844×10⁻¹⁴ 现值基点；全价复算的最大差为 2.6148×10⁻¹² 现值基点。我另以不等距日期 [1,2,3,5,7]、斜率上限 1，穷举 37 条整数折线。三组系数得到的绝对最大值 9、3、0 均与程序连续上界和给出的见证一致，含全零系数与重复尾和情形。[独立枚举](method-final-probe.py) · [极值和见证](method-final-observations.txt)

目视核对 `evidence/curve-shifts.png`，A、B 标出注册与注册后区间，共享相同纵轴尺度。C 展示覆盖组关键期限策略的可达冲击，与一阶最坏方向的定义一致。论文式推导和正文均限定零节点、分段间 Lipschitz 斜率上限、固定现金流和一阶盈余。正负见证的全价只验证这两条路径，有限幅度的全价全族寻优仍是另一个问题。无新增阻断性问题。

在冻结项目目录执行了以下命令，均成功。

```sh
python -B verify.py
python -B reviews/method-probe-v1.py
python -B check_envelope.py > /tmp/method-v3-21/hedge-v3.json
cmp evidence/envelope-validation.json /tmp/method-v3-21/hedge-v3.json
PYTHONPATH=. python -B reviews/method-final-probe.py
```
