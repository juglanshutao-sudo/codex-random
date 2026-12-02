# Crate AIs · 仓储扫码回放台

扫码枪给出 `]d2010952012345678810BCH42107`，接口只收到了 GTIN 和批号。串末尾的 `2107` 可以合法地属于批号。收货单如果要求序列号，用 `--require 01,10,21` 就会得到缺字段错误。恢复原扫描记录中的组分隔符后，可重新解码为批号 BCH4 和序列号 07，再输出供接口回放的原始字节。

面向排查收货字段映射的接口维护者。Dynamics 365 的公开流程把采购收货扫描映射到货品、数量、批号和有效期，且取决于设备分隔符和收货策略。GS1 物流指南 §10.2 又将同一托盘的信息分布在三个条码上。这解释了为什么应允许单独检查任一条码，并由维护者指定本次扫描期望的字段。此处的排障收益来自可复核的示例，未在企业现场测量。[Dynamics 365 仓库收货示例](https://learn.microsoft.com/en-us/dynamics365/supply-chain/warehousing/gs1-barcodes) · [GS1 Logistic Label Guideline §10.1–10.2](https://www.gs1lt.org/uploads/media/GS1_Logistic_Label_Guideline_1_.pdf#page=37)

## 运行与验收

在本项目目录运行。Python 3.8+ 标准库，离线使用，无安装步骤。

```sh
python3 -B demo.py
python3 -B -m unittest -v
python3 -B demo.py | diff - examples/receipt.txt

python3 -B crate_ai.py inspect --require 02,37 '(02)06400001111196(37)36'
python3 -B crate_ai.py encode '(01)09520123456788(10)BCH4(21)07' > /tmp/crate-ai-scan
python3 -B crate_ai.py inspect --year 2026 --require 01,10,21 < /tmp/crate-ai-scan
python3 -B crate_ai.py bracket < /tmp/crate-ai-scan
```

[回放输入](examples/receiving.json) 含 7 个记录。[实际回放结果](examples/receipt.txt) 保留了两个错误案例和五个成功案例。示例使用官方指南图中的 SSCC 和箱数条码，以及 Zint 手册中的商品条码。带有 Local 的记录为本项目构造。inspect、encode、bracket 检查单条扫描，pallet 合并一组扫描。成功返回 0；数据错误返回 2，stderr 为 JSON。CLI 用法错误由 argparse 打印。

## 读懂输出

| 输入 AI | 语义 | 处理 |
|---|---|---|
| 00、01、02 | 托运单元 SSCC、商品 GTIN、内装商品 GTIN | 18、14、14 位，分别以模 10 校验，保留前导零 |
| 10、21 | 批号、序列号 | 1–20 个 GS1 CSET 82 字符，含字母、数字及规定的标点 |
| 11、13、15、16、17 | 生产、包装、最佳食用、售卖截止、有效期 | YYMMDD，拒绝无效日历日；DD=00 以月末显示，precision 为 month |
| 30、37 | 可变数量、内装商品数 | 1–8 位数字，同时给出接收原文和整数 |

`inspect` 的 fields 保留输入顺序、重复项、原值与解释值。span、ai_span、value_span 为从零开始的左闭右开 Unicode 字符区间，可直接切片输入记录。span 含 AI 标记与数据，ai_span 只含标识符数字。变长字段后的 GS 位于字段之外。缺字段的位置在输入结尾，避免假装知道丢失的分隔符原本在哪。非法 UTF-8 的 byte_span 使用字节位置。

`encode` 输出原始 ASCII，不加换行。以括号输入时得到带必要 ASCII GS（0x1D）的净荷；原始扫描输入已有的 AIM 前缀会保留。`bracket` 输出可再次解析的括号文本（末尾加换行），去掉设备前缀。AIM 支持 GS1-128 的 `]C1`、GS1 DataMatrix 的 `]d2`、GS1 QR 的 `]Q3`。扫描字节中的组分隔符对应条码中用作分隔的 FNC1；第一位置的 FNC1 由扫描器识别，无须在净荷前添加 GS。stdin 允许一个末尾 LF 或 CRLF。括号文本中数据里的左括号写成 `\(`，右括号可写成 `\)`。字面 `<GS>` 可能是合法批号，工具不会替换它。预定义长度后或末尾的多余单个 GS 会记录 warnings 并在输出中移除，开头或连续 GS 返回错误。

日期默认按运行年份的前 49 年到后 50 年解释。归档重放可设置 `--year`。本工具校验单个条码的字段格式和明确指定的必需字段。pallet 在支持范围内汇总同一单位的条码并校验关联。扫描值无法核实编号归属、实物箱数或药品领域对精确日期的额外要求。暂不支持 Digital Link、图像解码与未知 AI。范围和输出实例见 [阶段记录](evidence/stages.md)。

## 整托盘核对

在收货位扫描同一实物托盘上的全部条码，每次扫描作为 JSON 数组中的一个字符串。将整组传给 pallet，数组位置决定条码编号（从 1 开始）。以下样本使用指南中的内容编号及数量，另配演示用托盘号、日期与批号，第四次重复观察数量。源文件顺序和到货顺序均可用于核对。

```sh
python3 -B crate_ai.py pallet --year 2026 --require 02,37,10,15 < examples/pallet.json
python3 -B crate_ai.py pallet --year 2026 < examples/mixed-pallet.json
```

第一条产出[托盘收货记录](examples/pallet-receipt.json)。箱数仍为 36，两次观察分别关联到第 1 和第 4 条扫描的原始位置。第二条演示串扫到另一托盘并出现两个箱数，返回 2，stderr 的 [issues](examples/mixed-pallet-errors.json) 同时列出两个 SSCC 和两个箱数的来源。成功输出的 origins 和错误中的 occurrences 均可用 carrier、span、value_span 找回原始扫描内容。

- pallet 要求一个可确定的 SSCC。物品号 01 与内装商品号 02 互斥；在本工具支持的 AI 中，02 与托盘箱数 37 必须一同出现，37 不能与 01 同用。批号、日期及可变数量需有关联的商品号，21 需 01。这些关联覆盖整个数组。仅有 SSCC 的托盘可正常接收。输入范围限于上表，词典中 8026 等其他主键路线需要更广的 AI 支持。
- 检查以接收的原文值为准。相同字段的原值完全一致时保留全部来源；同一扫描内的重复另有 repeated_ai 提示。36 与 036 即使解释为同一个整数也会标为接收数据不一致。单扫描三种输出均拒绝有冲突的记录。
- 无效扫描会按条码号汇总语法错误；全部条码可解码后才执行整托盘核对。有错误时不输出可被下游入账的收货记录。工具假设操作员将同一实物的扫描分为一组；两个相同商品的托盘若只扫到一个 SSCC，来源归属仍无法单凭字串证明。

## 参照与差距

2026-12-02 查阅下列文档与源码，运行了本项目 CLI 和测试。开发使用 Python、shell、网页查阅和 Superpowers 验证流程。项目负责人 P07。

| 参照及实际查阅位置 | 落实的能力和剩余差距 |
|---|---|
| [GS1 Barcode Syntax Dictionary](https://github.com/gs1/gs1-syntax-dictionary/blob/main/gs1-syntax-dictionary.txt) 的 AI 条目和 [日期 linter](https://github.com/gs1/gs1-syntax-dictionary/blob/main/src/lint_yymmd0.c) | 按 12 个常用 AI 的类型、长度、校验位与日期窗口判读，输入错误可切回源串。完整词典还包括更多 AI、公司前缀与跨条码关联约束。 |
| [GS1 Barcode Syntax Engine API，Overview](https://gs1.github.io/gs1-syntax-engine/) 的输入格式与双缓冲数据流 | 原始扫描、括号文本与有序字段可互换。本工具专注收货排障，没有这个引擎的 Digital Link 转换或跨语言 SDK。 |
| [Zint 手册 §4.11.3](https://github.com/zint/zint/blob/master/docs/manual.txt) 的括号、转义和原始 GS 例子 | 实际重放其 GTIN、批号、序列号示例；测试含括号的批号可往返。Zint 能渲染多种条码图形，本工具仅输出内容。 |
| [GS1 物流标签指南 §10.1、10.2](https://www.gs1lt.org/uploads/media/GS1_Logistic_Label_Guideline_1_.pdf#page=37) 的标签原图及 [Dynamics 365](https://learn.microsoft.com/en-us/dynamics365/supply-chain/warehousing/gs1-barcodes) 的采购收货映射 | 取物流标签中的编号与箱数检验输出，支持业务方声明单次或整托盘必需字段。Dynamics 的设备专用字符替换及库存入账属于外部系统。 |

代码独立编写。GS1 Syntax Dictionary 仓库采用 Apache-2.0；此处按有限公开规则独立实现，未附带上游字典或实现。指南、Zint、Microsoft 文档及其示例归相应权利人。示例注明来源，未分发其图像、程序或完整文档。

[独立终审](../_lab/batches/20261201-003cd6c1/reviews/P07-final.md) · [批次作品与复验](../_lab/batches/20261201-003cd6c1/README.md)
