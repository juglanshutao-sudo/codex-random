# HDU Ledger · FITS 传输校验清单

接收观测文件后，逐个核查 HDU（头和数据单元）传输后的完整性。输入未压缩的 FITS 文件或管道，得到物理字节边界、数据区和整单元的两份校验结果。可直接用 Python 3.9+ 运行，无运行时依赖。

## 运行

从本目录执行：

```sh
python hdu_ledger.py examples/night.fits
python examples/demo.py
python hdu_ledger.py --json examples/night.fits > night-report.json
python -m json.tool night-report.json
cat examples/night.fits | python hdu_ledger.py -
```

[运行入口](hdu_ledger.py) · [命令行演示脚本](examples/demo.py) · [示例原始 FITS](examples/night.fits) · [验收用例](tests/test_audit.py)

示例共 20,160 字节。HDU 0 有 6 字节图像；HDU 1 的表头横跨两块，8 字节行记录和 8 字节堆从 11,520 起；HDU 2 有 10 字节 ASCII 表数据。三个 HDU 的两项校验均应为 `ok`。演示在内存中改变主头、二进制表、ASCII 表填充，再截去最后一个字节，可看到每种变化影响了哪些单元。

## 如何读报告

所有索引和绝对偏移从零起算，端点采用半开区间。头区是 `[header_start, data_start)`。数据区实际内容占 `data_bytes`，其后填充至 `end_expected`。读取被打断时，`end_observed` 记录实际读到的位置。边界未知显示为 `?`（JSON 中为 `null`）。

|字段|覆盖的字节|判定|
|---|---|---|
|DATASUM|数据区以及到 2880 字节边界的填充|与头部十进制无符号数字串比较。|
|CHECKSUM|整个头区、数据区及全部填充|实测 32 位大端一补和应为负零 `0xffffffff`。|

两列可独立出现 `ok`、`mismatch`、`absent`（无卡）、`undefined`（空格串）、`invalid`（声明或布局不可用）、`truncated`（输入不足）。JSON 的 `card_offset` 指向相关声明卡，`computed` 给出实测和。头或数据填充损坏时记录发现的第一个错误字节；EOF 定位到第一个缺失字节。单凭一补和只能确定受影响的区间。

|退出码|报告|含义|
|---:|---|---|
|0|verified|所有单元两项声明可核验且通过。|
|1|failed|存在不匹配、损坏布局、错误填充或截断。|
|2|标准错误|输入或输出发生 I/O 错误，或参数有误。|
|3|unverified|读完全部布局，但部分校验声明缺失或未定义。|

## 实现范围

顺序读取 2880 字节头块；数据按至多 92,160 字节的片段累加。只保留定位所需头字段与每个 HDU 的清单行，可接收短读，不需要寻址。支持主数组、IMAGE、随机组、ASCII 表和带堆 BINTABLE；其他扩展按通用扩展尺寸跳过并核验原始字节。遇到无法确定下一块位置的头会停在该 HDU，保留之前的报告。本工具校验物理块与传输声明，列语义、科学像素值和压缩内容解码不在范围内。外层 gzip 数据可先用 `gzip -dc` 送入标准输入。仅凭收到的流无法判定是否有完整 HDU 从末尾整体消失。

## 复现与来源

```sh
python -B -m unittest discover -s tests -v
python -B tests/reference.py examples/night.fits
python -B tests/reference.py --generate /tmp/night-rebuilt.fits
sha256sum /tmp/night-rebuilt.fits examples/night.fits
```

后两类参考命令需要系统共享库 libcfitsio。若未安装该库，常规审计、演示、标准库测试均可运行，独立库对照测试会显式跳过。生成器在固定内容中写入由 CFITSIO 计算的校验值，项目内示例的 SHA-256 为 `e14050d5f0935ba975d62e145e441afa8ecfdd43a884d63aca0598e8a76bdcf9`。

[真实归档需求及三个参照](docs/references.md) · [V0 原型与实测数据](docs/v0.md) · [V1 验收记录](docs/v1.md) · [示例生成源码](tests/reference.py) · [MIT 许可证（含合成样例）](LICENSE)

## 多文件归档接收

`python hdu_ledger.py --json night1.fits night2.fits night3.fits > receipt.json` 按参数顺序核查每个文件。批次收据列出来源、各 HDU 及四种文件状态计数。无法打开的文件保留错误信息，后面的文件仍会处理。单文件 JSON 保持原有结构。多文件退出优先级依次为 I/O 错误 2、无效或失配 1、声明不全 3、全部核验 0。参数可包含一次标准输入。

当前可验证的数据限于常规 HDU。最后一个 HDU 后的完整非 XTENSION 记录可能属于 FITS 标准 §3.5 的特殊记录，此工具会在其开始处报告当前解析器无法确认的头。不能凭此判断该记录是否获得标准批准。截断的常规 HDU 仍按截断报错。

V4 独立复测发现写满设备在解释器退出时会重试刷新，把已处理的错误码 2 覆盖为 120。现在将输出刷新错误统一处理，在 Linux 的 /dev/full 上以文本、JSON 两条路径重新测试，均返回 2。[故障回归](tests/test_output.py)

[独立初审、修正及冻结版本复验](docs/reviews/README.md)
