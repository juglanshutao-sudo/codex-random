# 验证记录

实际环境为 Linux x86_64、CPython 3.12.14。运行均在项目目录，CLI、V0 与单元测试仅需标准库。绘图环境使用 matplotlib 3.10.8。协议先于探针与主程序写入，V0 探针独立于 V1 的源代码。批次提交沿革由批次负责人保管。

| 阶段 | 运行方式与输入 | 原始结果 | 据此作的决定 |
|---|---|---|---|
| V0 | `python docs/evidence/v0_probe.py`，32/64 粗细点、64 次余弦 | [四组节点均值](v0-output.txt) | 两个预测均满足；V1 保留手选偏移组作为可操作对照。 |
| V1 单例 | `python alias_lab.py inspect examples/common-blind.json --shifts 0 .0625 .125 .1875` | [控制台输出](v1-demo.txt) | 分开展示报警与积分值；手选组报警的同时积分准确。 |
| V1 相位 | `python alias_lab.py inspect examples/offset-sine.json` | [正弦与低频叠加](v1-sine.txt) | 边相不同即可让相同频率的共振项对无平移网格贡献 0。 |
| V1 实验 | `python alias_lab.py study --csv /tmp/alias-trials.csv` | [摘要](v1-study.txt)、[576 条完整记录](../../examples/trials.csv) | 预设共振族上通过改善判据。混合族固定组改善诊断，最终积分误差与嵌套一致。 |
| V1 回归 | `python -m unittest -v` | [7 项测试](v1-tests.txt) | 包括正弦移相符号、真实调用预算、输入验证、CLI 退出码与全样本解析对照。 |
| V1 异常 | `python alias_lab.py inspect examples/common-blind.json --n 3` | [标准错误及退出码](v1-invalid.txt) | 粗节点数必须为偶数，错误在计算前报告。 |

CSV 每行包含 family、case、谱系数、常数项、随机平移种子、方法、网格点数与偏移、全部均值、估计、两个诊断布尔值、实际求值次数及最大解析复核差，可逐行重算。“改善例”只表示同一信号由假收敛变为其他判定，最终精度另计。有限的随机相位即便分散仍可能共同漏检，V1 的 0/64 无法排除此情形。

演示图用同一个信号调用采样核心绘制；成图经目视复核并调整图例位置，两个面板的横轴单位不同，单独标注。原始低频残差的尾数可能随系统数学库改变。
