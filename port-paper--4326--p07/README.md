# 双口测量单

射频测量档案中的 `.s2p` 扫频文件，哪一行回损最低？正反向传输的幅值相同，相位是否也一致？双口测量单读取两端口 S 参数，输出带源行号的逐点复数矩阵、回损和互易偏差。它适合归档前的快速复核。项目 P07 负责人为本批独立开发代理。

## 运行

在项目目录用 Python 3.10 或更高版本运行。实测 CPython 3.12.14，Linux，无运行时第三方依赖。

```sh
python3 portpaper.py fixtures/thru-100-excerpt.s2p measurement-sheet
python3 portpaper.py fixtures/known-ri.s2p directional-sheet --min-rl-db 6 --max-delta 0.1
python3 -m unittest discover -s tests -v
```

输出路径应是现有父目录中的新目录。输入解析或写入失败返回状态 2，生成成功返回 0。越限条数显示在终端，归档会照常生成。已有测量单受保留，可选新目录重跑。

- [示例测量单](evidence/measured/report.md) 给出输入 SHA-256、参考阻抗、频点范围、指标判据及最差频率。公开实测摘样中，两端回损均在 9.6 GHz 处最低，分别为 7.272 和 7.169 dB。
- [逐频 CSV](evidence/measured/points.csv) 按矩阵行序 S11、S12、S21、S22 列出实部及虚部。Sij 表示从 j 口激励、在 i 口观察的波比。
- [规范化 Touchstone](evidence/measured/normalized.s2p) 按该格式要求输出 Hz、RI、S11/S21/S12/S22。保留两端共同参考阻抗，无重归一化。
- [异常见证](evidence/measured/witnesses.csv) 每个越限指标独占一行，给出源行、Hz、观察值、比较符和阈值。同一点可能出现多条见证。默认阈值下共 48 条，其中 34 条为互易偏差。

回损定义为 −20 log₁₀|Sᵢᵢ|，反射幅度为零时记 `inf`，大于一时回损可为负值。互易偏差取 |S₂₁−S₁₂|，量纲为一，保留相位差的影响。默认回损低于 10 dB 或互易偏差大于 0.01 时记录，阈值相等通过。这些阈值是示例筛选值，测量规范、噪声及器件的方向性由档案使用者解释。

## 输入范围

读 Touchstone 1.0 两端口单端 S 参数。支持 Hz、kHz、MHz、GHz 和 RI、MA、DB。角度为度，幅值 dB 用 20 log₁₀。选项行支持默认值、省略与重排、大小写混合；`#` 使用 GHz、S、MA、50 Ω。支持空行、行尾注释、科学记数、UTF-8 BOM 和 CRLF。允许 DC 点，后续频率须严格升序。DB 的 `-inf` 幅度作为零的兼容扩展。每频点一行九列。输出有效数字可往返双精度。

噪声段、Touchstone 2.x、其他端口数、Z/Y/H/G、逐端口阻抗及多行拆分记录超出范围。除明确识别的 `! Port Impedance` 扩展会报错外，普通注释仅供原档查阅。输入应在双精度范围内，数值校验覆盖有限性、负 MA 及幅值溢出。数据量受内存限制。工具不负责校准、去嵌、外推或设备合格认证。

## 测量来源与许可

`fixtures/thru-100-excerpt.s2p` 源于 scikit-rf v1.6.2 时域反射实验的 **measurement** 目录。实验记录为 2018-02-19 使用 Anritsu MS46524B 对 100 mm FR-4 微带直通件做完整双端口校准后的测量。扫频 1 MHz 至 10 GHz，步长 1 MHz，IF 带宽 1 kHz，功率 0 dBm。保留文件头、首个样点及原始序号 100、200、…、10000 的行与原始精度，共 101 点；所有示例统计仅针对摘样。上游 BSD-3-Clause 通知及免责条款随附。原档 SHA-256 为 `d6cde91d1abc82e8e00d636548e3d437ad7172964bae269fed87f308340213c4`。[实测原档](https://raw.githubusercontent.com/scikit-rf/scikit-rf/v1.6.2/doc/source/examples/networktheory/tdr_measurement_vs_simulation/measurement/P1-MSL_Thru_100-P2.s2p) · [实验说明](https://github.com/scikit-rf/scikit-rf/blob/v1.6.2/doc/source/examples/networktheory/Time%20domain%20reflectometry%2C%20measurement%20vs%20simulation.ipynb) · [上游许可证](fixtures/LICENSE-scikit-rf.txt)

代码、构造的 75 Ω 方向性网络及本项目原创内容使用 [MIT 许可证](LICENSE)。派生的实测摘样及输出保留上游许可。参照、验证命令与阶段证据见[研发记录](docs/development.md)。

## 同相或反相入射会改变结论吗

运行 `python3 portpaper.py fixtures/thru-100-excerpt.s2p coherent-sheet --passivity-tol 0.001`。在两口共同实参考阻抗的前提下，算法计算每个频点散射矩阵的最大奇异值，并给出达到它的一对单位入射复振幅。单独从每个口测得的传输幅度都不超过 1 时，相干组合仍可能得到大于 1 的增益。读者可以把所给激励乘回原矩阵核验。阈值含用户选择的绝对容差；这里只筛查离散测点。[101 个测点及激励见证](evidence/passivity.csv)
