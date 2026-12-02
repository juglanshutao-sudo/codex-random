# 开发与校验记录

## 真实需求和参照

NanoVNA Saver 在电脑端接收仪器扫频并导入导出一端口和两端口 Touchstone 文件。归档人员需要在失去原始仪器界面后确认参考阻抗与测量方向。上游微带线实验另展示了全双口 VNA 实测档与模型档并存的工作流。本项目直接处理导出的文件，未开展用户访谈。

| 参照与接触方式 | 对本项目的具体影响 | 参照覆盖更广的部分 |
|---|---|---|
| [NanoVNA Saver README](https://github.com/NanoVNA-Saver/nanovna-saver/blob/main/README.rst)，阅读功能文档 | 从离线扫频档开始，保留原始行号，避免推测缺失方向的物理意义 | 仪器采集、实时显示、VSWR 图 |
| [scikit-rf Networks](https://scikit-rf.readthedocs.io/en/latest/tutorials/Networks.html) 与 [1.6.2 读取器](https://github.com/scikit-rf/scikit-rf/blob/v1.6.2/skrf/io/touchstone.py)，阅读文档、代码并实际运行 | 比对其复数矩阵排列及 reciprocity 指标，用 Network 独立回读原始和导出测量 | 仿真元数据、级联及多端口分析 |
| [Qucsator 检查器](https://github.com/Qucs/qucsator/blob/e995f9acc71a8c7319286944e4a1692318b9dd80/src/check_touchstone.cpp)，阅读源码 | 它独立处理二口 21 顺序、噪声段及频率单调性。本工具逐频校验并对不支持的数据行给出源位置 | 可提取噪声数据供仿真使用 |
| [IBIS Touchstone 2.0 规范](https://ibis.org/touchstone_ver2.0/touchstone_ver2_0.pdf)，阅读其中 Version 1.0 规则及示例 | 确定可重排的选项、默认值、每频点九列和 11/21/12/22 次序 | 规范另定义多端口、混合模式和矩阵格式 |

## V0 · 先验证最难发现的错位

先写手算回归，首次执行因读取器尚未创建而失败。实现转换后以三种编码表示同一点，使 S21 为 +0.5j 而 S12 为 −0.25，另有零反射和单位反射。检验四个矩阵位置、单位换算、无穷回损及互易偏差 √0.3125。运行 `python3 -m unittest discover -s tests -p test_core.py -v`。[首次核心通过结果](../evidence/v0.txt)

## V1 · 做出可交付的测量档案

新增文件读入、带行号的格式错误、Hz/RI 归一化、CSV、逐项见证与中文测量单，写完后整体发布新目录。测试覆盖三种编码、手算方向网络、实测摘样、阈值等号、已有目录及坏行不留下半份报告。测试中纠正过一条源行号期望，空行计作一行。运行 `python3 -m unittest discover -s tests -v`。[V1 测试](../evidence/v1-tests.txt)

使用 scikit-rf 1.6.2 实际读取原档和生成档，比较全部 101 个 Hz 值、两端 z0、404 个复数，与第三方计算的 303 个指标交叉核对。CSV 一同核验。可在独立环境重跑：

```sh
python3 -m venv .venv
.venv/bin/pip install scikit-rf==1.6.2
.venv/bin/python tests/check_skrf.py
```

[独立库运行结果](../evidence/scikit-rf.txt)。公开测量只覆盖一件微带直通件；幅相转换的方向性和零值边界由构造样例单独检查。V1 尚无按相邻频点合并越限的摘要。

## V2 与 V3

P10 评审发现，当互易偏差为 1、阈值为 0.9999999 时，原 Markdown 同时显示最差 1 和阈值 1，掩盖了越限的原因。V2 改用可往返浮点表示并归一零值，CSV 原有判据与行号不变。V3 增加按最大奇异值筛查相干双端激励和可回代的单位奇异向量，验证覆盖零矩阵、方向性网络、复相位叠加、理想直通与实际测量。互易与无源性是不同问题，因此分别给出两套量和单位。
