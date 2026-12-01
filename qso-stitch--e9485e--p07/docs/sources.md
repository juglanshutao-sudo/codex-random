# 格式与操作工作流的来源

查阅日期为 2026-12-01。运行时使用 Python 标准库；以下来源用于核对格式、典型操作与适用边界。

| 已查阅的章节 | 原有能力及项目取舍 | 权利与使用范围 |
|---|---|---|
| [ADIF 3.1.6，IV.A.1–7](https://adif.org.uk/316/adif_316_annotated.htm#ADI_File_Format) | 定义长度前缀、可选头部、USERDEFn、APP_ 和记录终止符。IV.A.6 中 WN4AZY 的简短规范示例单独收入 samples/spec-wn4azy.adi，用它验读 HHMM 和无头记录。格式规范没有决定两本日志间应合并的事件。项目支持 ASCII ADI，并对损坏的结构保守停止。 | 规范来自 ADIF 开发者，权利归原作者。仅使用该字段示例作互操作性测试，未打包规范、模式数据库或第三方实现。 |
| [ARRL，Logbook of the World – ADIF Output](https://www.arrl.org/adif%20) | 官方说明展示本地日志与下载报告合并 QSL 的需求，给出已通联呼号、日期、时间、频段、模式以及不同上传来源的情况。本工具读本地导出文件，遇到两侧 MODE/SUBMODE 不一致保留各条。LoTW 可以映射模式，因此此策略可能漏配。 | 说明与服务为 ARRL 所有。仅引用工作流；未使用登录凭据、下载个人通联或复制帮助正文。 |
| [DXKeeper，Import Options / Duplicate Checking](https://www.dxlabsuite.com/dxkeeper/Help/Import.htm) | 可设分钟容差，启用重复项检查、补入缺失信息，并可增加地理判定。本项目用秒级容差、孤立一对一和可编辑候选清单处理野外电脑与台站日志，在导入前保留双方字段证据。项目未实现 DXKeeper 的数据库、奖项或地理校验功能。 | DXLab 帮助资料归其发布方；查阅功能说明，未复用软件、截图或数据库。 |
| [adif-io 0.6.1 项目页](https://pypi.org/project/adif-io/0.6.1/) | 该库将头与通联列表读为映射，并说明非 ASCII 文件的编码和长度约定。本实现限定 ASCII，保存字段类型和换行，另建一对一日志工作流。 | PyPI 标注 Apache Software License；未引入、修改或分发该库。 |

field.adi、shack.adi、field-card.txt、所有冲突和裁决由项目作者独立构造。呼号及时间用于演练，不表示一次经过确认的实地通联。evidence/ 中的 JSON、ADI、清单及实跑输出均由本项目 CLI 生成。
