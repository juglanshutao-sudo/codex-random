# 需求、参照及差距

工程问题是定位实际争用 X、悬空 Z 和没有记录的时间，尤其是局部窗口。Verilator 的覆盖文档说明逐位计数也可能包含在单个时步内发生而 trace 没有显示的毛刺。Icarus 的写出实现为暂停转储另设 `show_this_item_x`，并能实际生成 `$dumpoff` 及 X 占位。两项资料支持区分“变化计过多少次”和“源文件中某状态持续几刻”这项需求。未进行工程师访谈。[Verilator 的 Toggle Coverage](https://verilator.org/guide/latest/simulating.html#toggle-coverage) · [Icarus 写出实现](https://github.com/steveicarus/iverilog/blob/8b25229ed021c6c33a5ea7c050a42f799b95763a/vpi/sys_vcd.c)

| 参照 | 已实际查验 | 设计目标与 V1 差距 |
|---|---|---|
| Icarus Verilog | 检查 VCD 写出代码，实际编译双驱动器电路，获得 [5,8) 争用和 [10,13) 暂停两个区间。 | 按 dumpoff 指令判断不可观测时段。覆盖了 Icarus 12.0 的真实输出，其他模拟器的私有扩展需另行验证。[源码](https://github.com/steveicarus/iverilog/blob/8b25229ed021c6c33a5ea7c050a42f799b95763a/vpi/sys_vcd.c) |
| PyVCD | 读取 0.5.1 发行包的 reader.py，在两份样本上运行 tokenize，检查源行、标识码、dump 指令、向量及同刻三笔写入。 | 把源行和别名带入独立 CLI 的 CSV。PyVCD 也接受部分九态和额外声明，本工具限定数字四态。[PyPI 发行版](https://pypi.org/project/pyvcd/0.5.1/) · [探查输出](../evidence/risk-probe.txt) |
| GTKWave | 查看项目说明及查看器命令，可打开 VCD、FST、GHW。 | 用层级名和源时标使结果便于回到查看器追踪。V1 交付文本 CSV，没有提供 FST、交互波形光标或 GTKWave 存档。[项目 README](https://github.com/gtkwave/gtkwave/blob/e40ba7937336824f12f7db870ea36f6f090dd90d/README.md) |
| Verilator | 阅读 Toggle Coverage 对逐位边沿、时间步内毛刺、层级折叠和稳定前计数的说明。 | 对源 VCD 留下的同刻写分别保留记录，再计算最终状态的驻留。V1 无法跨越模拟器的输出采样精度恢复内部变化。[覆盖语义](https://verilator.org/guide/latest/simulating.html#toggle-coverage) |

## 实验来源

实测环境为 Debian trixie amd64、Python 3.12.14。模拟器使用 Debian Icarus 12.0-2+b1 包，SHA-256 为 `febe027d2d3f5a7e570844d55758339ab5490acc09f404f214a8719d89d07056`。驱动源码和观察窗口均保留在本项目中。独立读 token 使用 PyVCD 0.5.1 wheel，SHA-256 为 `a27461a3f64e89f59b3fbd2c1f554b91d21c6f50d864ca134ad8f43513c6ff03`。在装有该版本的 Python 环境中运行 `python3 tools/risk_probe.py` 可重建探查记录。[Debian 包](https://deb.debian.org/debian/pool/main/i/iverilog/iverilog_12.0-2+b1_amd64.deb) · [PyVCD 发行包](https://pypi.org/project/pyvcd/0.5.1/#files)
