# 需求、参照与数据来源

CW Academy 的 Fundamental Curriculum 第 2 节作业要求学员听一个词、模仿发送，练习自己的姓名和台址，并用指定的字符速度与较慢的间隔练习。后续作业要求录下自己的发送。由此选择了「保存个人键迹、比较候选、核对后重训」这个练习流程。课程验证了训练场景，尚未以访谈验证学员对本工具的接受度。[CW Academy 教材](https://cwops.org/wp-content/uploads/2025/04/CW-Academy-Fundamental-Curriculum-v2.0.htm)

| 参照 | 查到的机制 | 落地的选择与差距 |
|---|---|---|
| [Morse Code World Sending Practice](https://morsecode.world/labs/sending-practice/) | 关掉自动键控器可保存手发原始节奏。支持模拟鼠标键、发送结果和按元素设定时长。 | 终端鼠标录入真实按下/松开间隔，CSV 可导入独立记录器的时间戳。当前只接收离散键边沿。 |
| [Fldigi CW Configuration](https://www.w1hkj.org/FldigiHelp/cw_configuration_page.html) | CW 接收可跟踪发送速度，支持 Farnsworth 设置。 | 将按下和三类间隔分别拟合，提供显式录制速度乘数。持续变速、接收音频及射频滤波属于 Fldigi 更完整的场景。 |
| [Tiny ML Morse Decoder](https://github.com/obedbabington/tiny-ml-morse-decoder-rpi5) | GPIO 按钮的按下时长形成每个字母的输入，公开 450 条 A–J 手收样本，字母结束由超时确定。 | 对实测按下时长单独评估，并将其限制与全句模拟指标并列。主流程保留词内和词间的松键时长，可展现多种分词。 |
| [ITU-R M.1677-1](https://www.itu.int/rec/R-REC-M.1677-1-200910-I/) | 国际摩尔斯字符和间隔规范。 | 实现 A–Z、0–9 及 1/3/7 单位的时长对照模型，未实现标点、重音字母和程序符号。 |

## 数据与发布范围

- `make_examples.py`、演示词表、全部语句和 `examples/` 中 12 条训练、24 条留出、1 条练习键迹及 CSV 教学样例由本项目生成。每条合成记录使用独立确定种子，模拟同一只「短划」的手，用于检查软件行为。完整句子的实测发报员准确率仍待采集。
- 实测补充取自上表 Tiny ML Morse Decoder 的 `training/morse_code_data.csv`。该项目作者将 450 条记录描述为手工采集；原文件的四列数字是微秒级按下时长，多余位置以零填充，第五列是字母标签。采集时间、会话和发报员标识未提供。项目未把该 CSV 或上游代码打包发布。保存的是本项目计算的参数、汇总、错误行号及第 81 行四个时长测量值供复核。字母为上游标注，时长类别为模型推断。[上游原始文件](https://github.com/obedbabington/tiny-ml-morse-decoder-rpi5/blob/main/training/morse_code_data.csv)
- 已通过 GitHub 连接器读取原始 CSV 的 Git blob `03175963dc492883ba451b2844653710020130c3`。复算命令按原始字节校验该 blob，保留 CRLF 和行尾空格。[固定版本数据 API](https://api.github.com/repos/obedbabington/tiny-ml-morse-decoder-rpi5/git/blobs/03175963dc492883ba451b2844653710020130c3)
- 本项目算法、代码和文档为独立编写；上述教材和软件仅作机制参照。无模型权重下载、云端 API 或素材依赖。程序只在本机记录和训练；保存的 JSON 包含用户输入的文字、编号以及键迹。
