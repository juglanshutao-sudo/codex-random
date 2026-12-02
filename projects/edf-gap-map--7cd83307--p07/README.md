# Record Islands · EDF+ 采集时间索引

本批交付核对已通过。被审版本、复验命令与结论见[独立评审记录](reviews/README.md)。

一段记录停了三秒，再打开按样本拼接的数组，停采前后的两个样本可能紧挨在一起。Record Islands 从文件内每个数据记录的 TAL 读回实际写入的起点，列出采集区间、停采区间和事件。它适合在把注释对齐到各通道、导出到表格之前核对文件时间轴。

## 从示例开始

在本目录运行。仅需 Python 3.10+ 标准库。示例二进制已包含，无需安装依赖。

```sh
python3 islands.py summary examples/three-records.edf
python3 islands.py spans examples/three-records.edf
python3 islands.py events examples/three-records.edf
python3 islands.py sample examples/three-records.edf 0 8
python3 islands.py time examples/three-records.edf 0 4
```

查看 `summary` 确认输入类型、文件头本地时间、采集秒数、内部空档秒数以及可选通道 ID。示例第一个通道的全局样本 8 位于第 2 号记录，时间为 5.125 秒。查询 4 秒得到空档区间 [2.125, 5.125)。第三个通道（ID 2）每秒 3 个样本，其全局样本 7 的时间是精确分数 131/24 秒，可以直接作为 `time` 的参数。导出时用重定向保存 `spans` 或 `events` 的标准输出。结果示例见 [区间 CSV](evidence/spans.csv) 和 [含非 ASCII 事件的 CSV](evidence/events.csv)。

## 时间与编号

- 经过秒数从文件头本地日期和整秒起算。第一条记录可以落在该秒中间，第一条之前的零头不算停采。EDF 头部没有时区。日期跨午夜时会进位。
- 数据记录、信号和各信号全局样本均从 0 开始。注释轨占用信号 ID。全局样本号只累计普通信号真正存储过的样本。
- 区间左闭右开。`time` 返回覆盖该时刻的采样格，其 `elapsed_s` 是采样格起点，`offset_s` 是查询相对该起点的偏移。文件前、后、内部空档和空记录集分别标记。样本时刻用有限小数或既约分数表示，本地时钟若有循环小数则附加精确分数。
- 事件保留 TAL 的文件头相对起点、可空时长、原始 UTF-8 文字、物理存放它的记录和注释轨。一个事件可落在所属数据记录之前。CSV 可包含引号和多行字段，建议用 CSV 解析器读取。

## 处理范围

读取正时长、含普通信号的 16 位 EDF+C 和 EDF+D。记录数为 -1 时以完整文件长度推导。读取器根据各信号的每记录样本数定位所有注释轨，跳过波形字节，逐记录校验起点顺序及 EDF+C 连续性。读完整份索引后才输出，遇到截断、空时钟、非法 TAL 或矛盾的时间区间时返回状态码 2，诊断写向 stderr。

文件应已写完且可随机访问。一次扫描的索引内存随记录数及事件数增长，单条样本查询为常数时间，已建立索引的逆查询用二分查找。支持读取器复用，见 `read_timeline()`。普通 EDF 缺少逐记录时间证据，BDF、零时长点记录与纯注释型 EDF+ 超出此版样本索引范围。该工具反映设备写入的时间，无法据此评估硬件时钟精度。

## 复现

```sh
python3 examples/make_fixture.py
python3 evidence/v0_probe.py
python3 -m unittest discover -s tests -v
```

示例是按公开格式手写的合成文件，生成器和该示例以 CC0-1.0 提供。两条波形分别为 4 Hz 和 3 Hz，两条注释轨与波形交错。参见 [需求及来源比较](research.md)、[迭代与证据](iterations.md)。

## 核对连续拼接对事件定位的影响

```sh
python3 islands.py alignment examples/three-records.edf 2
python3 islands.py time examples/three-records.edf 0 -1/8
```

`alignment` 针对所选普通通道逐事件导出两种样本位置。第一种按 TAL 记录时钟查询，第二种假设相同数量的记录从首记录起点无间断地排列。两者都用向下取整定位采样格。表格给出事件编号、存放记录和注释轨，可按事件编号对照同一文件的 `events`。第二种结果是明确设定的基线，不代表某个第三方软件的实测输出。[示例 CSV](evidence/alignment.csv)

**跨工具样本。** MNE issue 13429 的提交人提供的合成文件含两个 100 Hz 通道。读回记录 0–2 秒与 3–5 秒，发现中间缺 1 秒。每个通道中，3.5 秒的事件按 TAL 落在样本 250，拼接基线给出 350。4.5 秒的事件按 TAL 落在样本 350，拼接基线已超出文件。8 对「事件 × 通道」中，4 对一致，2 对偏移 100 个样本，2 对超出拼接时间范围。[复验结果](evidence/upstream-alignment.json) · [上游工单](https://github.com/mne-tools/mne-python/issues/13429)

要独立复验，下载工单的合成附件并运行下列命令。复验脚本核对固定 SHA-256，通过命令行重读两种对齐结果，再将每个时刻从样本号反查。核心 CLI 及内置示例均可离线运行。

```sh
curl -fL https://github.com/user-attachments/files/22546797/basic_EDF_D.txt -o /tmp/basic_EDF_D.edf
python3 evidence/replay_upstream.py /tmp/basic_EDF_D.edf
```

EDF+ 在 2084 年后的短日期年份写作 `yy`。读取器校验完整 Startdate 字段的日期、短日期的日月与实际公历天数。头部没有可用完整年份或两个日期冲突时，错误信息写到 stderr。
