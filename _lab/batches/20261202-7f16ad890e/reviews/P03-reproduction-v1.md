# P03 Repeatability Ledger 独立复现与反例评审 V1

**结论：通过本项独立评审。** 6,000 次模拟和记录的覆盖率完全重现。结论限于六个生成条件中两个单独端点的覆盖率。评审人 /root/reproduce，未参与实现。冻结代码 b34a5ce8c85129cf07f96d8a9094f3312a6ab1a3。源目录 repeatability-ledger--7f16ad890e--p03，逐文件核对 Git blob ID。环境为 Linux，CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。

## 复现与原始记录检查

阅读 protocol.md、README.md，核对 study.py 的抽样、种子派生、汇总，以及 agreement.py 的工件矩估计和 bootstrap。由冻结副本执行：

```sh
sha256sum -c evidence/protocol.sha256
python study.py run --out /tmp/repro7f-v1/out03
python check.py /tmp/repro7f-v1/out03
python figure.py /tmp/repro7f-v1/out03/summary.csv /tmp/repro7f-v1/out03/coverage.png
diff -r evidence/reference /tmp/repro7f-v1/out03
```

校验 5 项测试、36,000 个唯一方法端点、108 行摘要和 6 个复盘区间。6 个输出文件均逐字节相同。独立读取 trials.csv.gz，以真值 0.4±Φ⁻¹(.975) 是否落于原始两列区间计算命中，按（种子，试次）配对。平衡高相关的下/上端点，A 分别命中 679/670 次，B 为 895/899 次，分母各为 1,000；B−A 差值减去 1.96 倍配对蒙特卡洛标准误为 .19048/.20294，均超过注册的 .05。信息性重复的 B 为 14/704 次，C 为 917/939 次，C−B 的对应下限为 .88285/.20364。独立行设计 A 为 961/942 次；八件完全重复时 B 仅 722/755 次。

## 不添加独立信息的复制

对三个工件的差值 −1、1、3 各重复完全相同的行，直接调用 agreement.py 的 estimates。复查命令如下。

```python
import numpy as np
from agreement import PartMoments, estimates
for copies in (1,10):
    p = PartMoments.from_pairs(np.repeat([0,1,2],copies),
                               np.repeat([-1.,1.,3.],copies),np.zeros(3*copies))
    print(estimates(p,np.arange(3))[:2])
```

每件一次时 B 与 C 都给出 [−2.91992797, 4.91992797] µm 的点界限。改为每件复制十行后，C 点界限未变，B 收缩至 [−2.25532299, 4.25532299] µm。这与普通行样本标准差分母从 2 到 29、工件数仍为 3 一致。该探针仅解释点估计；前述模拟另衡量置信区间。没有影响模拟结论的重要问题。可选深化为在复制数递增时分别展示 B/C 的点估计与区间宽度。
