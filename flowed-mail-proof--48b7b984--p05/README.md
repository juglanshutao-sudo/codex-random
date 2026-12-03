# 邮件软换行校样

一封邮件有 11 个正文行，显示时却只剩 10 个。在 Mozilla 的真实来件中，归档脚本给表格最后一行留了空格，又把正文标为 `format=flowed; DelSp=yes`。于是接收端将后续空行并入了表格行。此工具为归档编辑导出指定栏宽的纯文本文稿、一份可重新打开的 MIME 正文，以及能从输出段追到源行的 JSON 校样单。

## 用自己的邮件做一次校样

Python 3.10+，仅标准库，实测 3.12.14。下载本目录，在其中运行。目标目录须尚未存在，其父目录须存在。

```sh
python flowed.py parts examples/handover.eml
python flowed.py proof examples/handover.eml proof-24 --width 24
python flowed.py proof examples/handover.eml inventory --part 2
python flowed.py proof proof-24/reflow.eml reread --width 48
python -m unittest -v
```

`parts` 给出部件号、类型、字符集和附件标记。单个非附件纯文本正文会自动选中，多个候选须给 `--part`；附件可显式选中。嵌套 multipart 用 `2.1` 一类地址。嵌套的整封 message/rfc822 邮件需单独导出后读取。

| 输出 | 编辑用途 |
| --- | --- |
| [proof.txt](demo/width24/proof.txt) | UTF-8、LF 的阅读稿。引用各行加可视引文符。独立固定行、表格和签名保留，行宽可能因此超过设置。 |
| [ledger.json](demo/width24/ledger.json) | `physical` 说明每行的引用深度、填塞、尾部空格、是否删除 DelSp 标记。`units` 的 first 与 last 是解传输及字符集后的正文行（从 1 起、两端含），display_lines 和 mime_body_lines 是两种制品的对应范围。 |
| [reflow.eml](demo/width24/reflow.eml) | 独立 MIME 正文，含 Content-Type 与传输编码，供重读或嵌入。接收方按规范能恢复文本、引用深度、签名、段与独立固定行。 |

原创样信是一份阅览室夜班交接记录，兼有英文与中文、固定栏位和单独附件。例中阅读稿第 4–5 行来自源行 3–4，都是一层引用；第 6 行来自源行 5，行内第二个 `>` 是正文。JSON 的 `fixed-over-width` 提醒编辑这里保留了固定行。遇到软行后引用深度突变、签名或直接结束，`warnings` 写明上一行的行号与原因。

## 哪些字符决定边界

先解 7bit、8bit、binary、base64 或 quoted-printable，再严格按声明字符集解码（未声明按 US-ASCII）。只把 CRLF、LF、CR 作为行结束。在 flowed 正文中，依次计数行首 `>`、删除一层填塞、判别 `-- ` 签名，再把尾部 ASCII 空格认作软断行。DelSp=yes 恰好删除一个标记；no、未知或缺省值保留这个空格。只有同深度后续行才属于同段。一个软行后的同层空固定行是该段的一部分。

为了能再次校样，重新编码的短段也由软行与固定终止行组成；生成时防止把段中的 `--` 错编码为签名。固定输入整部保留为 fixed；其中的 `>` 和末尾空格都是普通文本。输出统一 UTF-8，ASCII 短行用 7bit，含非 ASCII 或超长物理行用 base64；附件、信封和原传输头不随重编码输出。

## 真实邮件复现

```sh
python tools/fetch_case.py newline.eml
python tools/probe.py newline.eml
python flowed.py proof newline.eml mozilla-24 --width 24
python tools/case_result.py newline.eml
```

首条命令需要网络，只写全新文件并核对附件的完整 SHA-256。附件作者未为样信单独标明再分发授权，仓库提供获取程序、哈希与无正文的[实测结果](evidence/real-case.jsonl)。附件 817 字节，物理行 7 尾字节为 0x20，行 8 为空，合并为 30 字节内容；同正文按 fixed 解释会保留 11 行。两种导出栏宽（24、72）重新读取均恢复相同的 10 个单元。报告人在邮件中删掉 flowed 声明解决自己的问题，此工作流可帮助遇到类似来件的编辑定位源行；此项目尚无编辑采用或效率测量数据。[原报告](https://bugzilla.mozilla.org/show_bug.cgi?id=1934823)

## 验收与边界

- 合法 flowed 输入在两种宽度导出后，重读得到相同的单元类别、引用深度与正文。错误深度、签名和正文末端不串段，固定部件保留逐行内容和末行是否终止。
- 宽度按近似显示格计算，制表位为 8、宽字符为 2、组合标记为 0；普通长词保持完整，尽量在空格或中日韩宽字母处断行。精确的字体字宽、emoji 字素簇与完整 Unicode 断行规则不在本版能力内。输出校样只使用规范所传达的软断意图；中转已删除的尾空格无法重建。
- 传输错误、解码错误、NUL 与部件选择错误退出 2。每份制品只处理一个 text/plain 部件。参考日期、决策与许可见[参照记录](evidence/references.md)。阶段记录见[验收记录](evidence/stages.md)。

传输保护及两次改进的比较见[阶段证据](evidence/stages.md)。[独立评审](reviews/alpha-v1.md)发现的三处问题已修正。[最终独立复验](reviews/alpha-final.md)在固定版本重测通过。

[当前版本独立复验、冻结源码与初审记录](reviews/DELIVERY.md)
