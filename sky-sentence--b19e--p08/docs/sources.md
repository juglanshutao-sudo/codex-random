# 需求、参照与来源

2026-12-01 查阅。源码、测试和合成交错流由 P08 实现者编写，运行只依赖 Python 标准库。没有复制 pynmea2、gpsd 或 Signal K 的源码。

| 直接观察及使用范围 | 对本项目的决定与差距 |
| --- | --- |
| Signal K 维护者 tkurki 在 2025-10-12 的 [议题 264](https://github.com/SignalK/nmea0183-signalk/issues/264) 说明船载转换链中，单台传感器可能输出多个 talker，现有来源表示难以表达这一点。阅读了议题正文。 | 目标用户为离线核查一台接收机的 GNSS 记录人员。假设他们需要保留同一物理源的多个 talker 和冲突证据。可观察的改善是同一导出保留每个观测的 talker、页及行号。没有对用户节省的时间作测量。 |
| 阅读了 [Trimble Alloy GSV 文档](https://receiverhelp.trimble.com/alloy-gnss/en-us/NMEA-0183messages_GSV.html) 的八条厂商示例和字段表。 | 八页使用跨 talker 连号。默认按 talker 分组会得出两份残缺报告。针对已知设备提供选择，逐个保留真实观测，不猜测产品型号或改写错误校验。 |
| 阅读了 [GPSD NMEA Revealed](https://gpsd.gitlab.io/gpsd/NMEA.html#_gsv_satellites_in_view) 的 GSV 及 NMEA 4.11 信号表。 | 检查末尾信号 ID、填充空组与空 SNR。gpsd 是广谱设备服务；本工具专注离线证据与分组推断，可读单接收机的行协议。 |
| 阅读了 [pynmea2 的 GSV 类](https://github.com/Knio/pynmea2/blob/master/pynmea2/types/talker.py) 的四组卫星字段。 | 参照单句解码的字段次序，以跨页的行号、缺页和观测冲突补足离线审计。未调用 pynmea2 来代替实现或验证。 |

## 输入与授权范围

`examples/trimble-alloy.nmea` 只记录上述 Trimble 页面八条数值协议样例，同序、保留原校验值，以 LF 分行。它是已发表的厂商示例，未进行实机采集。网页材料权利属于 Trimble，页面未标出自由许可。出处与校验作为事实性测试材料单列，未复制手册图像或正文。样例 SHA-256 为 `baa784fa168e07c66c326f165663ac24a4dcd9942cde86c9fd31579f0cc55a01`。`examples/interleaved.log` 由同目录生成器写出，所有观测均为作者构造。此处没有赋予第三方素材新的许可证。

两份网页和源码查阅时的 SHA-256 分别为 Trimble `10fb3736c1646308c32cfed0e023e1fc2d15b42df985f7f5c2227e0a51c36aa5`、GPSD `45c90379363aabd745a54872b5ba3437eb43efc67f480734e6c1ee3e9cdb27ce`、pynmea2 `dacfe523dd1ed177925066db3426f0465fe396d1431697508b3b2aec365bf668`。GPSD 文档及议题仅作参考。pynmea2 的 [许可文本](https://github.com/Knio/pynmea2/blob/master/LICENSE) 采用 MIT 条款。未将 GPSD、pynmea2 或手册网页随项目分发。

## V3 来源分离

u-blox M9 ADR 5.15 接口说明给出源标签为 1 的第二输出流及带独立校验的 GGA 示例。复核此公布的报文作非 GSV 输入，再以同一标签语法验证 GSV 分组。GPSD 的 AIVDM 文档 TAG block 章节给出 s、c 的语义及独立校验。查阅的是文档及例句，未连接实机。[u-blox 接口说明，第 38 页](https://content.u-blox.com/sites/default/files/documents/M9-ADR-5.15_InterfaceDescription_UBX-22037101.pdf#page=38) · [GPSD TAG block 描述](https://gpsd.io/AIVDM.html)

`examples/tagged.nmea` 的 east/west 名称、卫星与时间是合成数据，模拟两个来源对同一 talker 和信号交错输出；u-blox 公开例句只用于测试已知标签校验（s:1 → 78），未分发手册或第三方程序。四行原始载荷、导出与冻结 V1 的前后对照分别见 examples/tagged.nmea、evidence/v3-tagged.jsonl 和 evidence/v3-run.txt。
