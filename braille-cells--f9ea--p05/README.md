# Braille Cells · BRF 点位与版面校验

盲文出版校对人员可以用它测量一本 BRF 的页数、最长行、最高页，并直接定位超宽行、超高页与无效单元。`decode` 把已转译的北美六点 BRF 变成 Unicode 盲文，`encode` 将校对后的点形写回 BRF。处理对象是六点字形及版式；语言翻译、缩写校对与设备驱动由专门工具完成。

## 试用一份双页标签校样

需要 Python 3.8 及以上版本，标准库即可。请在本目录运行。原创样本包含房间号、大小写和数字指示符、CRLF、尾随空白格与换页符。

```sh
python3 braille_cells.py check examples/label-proofs.brf --width 9 --height 3
python3 braille_cells.py decode examples/label-proofs.brf -o proof.txt
python3 braille_cells.py check proof.txt --from unicode --width 9 --height 3 --json
python3 braille_cells.py encode proof.txt -o restored.brf
cmp examples/label-proofs.brf restored.brf
```

此样本为两页，每页三行，最长行九格。项目内附已保存的 [Unicode 校样](examples/label-proofs.utf8)。在能保留原始行尾的 UTF-8 编辑器里把一处 `⠁` 改成 `⠃`，重新运行 `encode` 即可将对应 BRF 单元从 `A` 改为 `B`。将上例限制改成 `--width 8 --height 2`，会报告两页的第一、二行第九格以及第三行第一格。

定位第 1 页第 2 行第 7 格时，可以查看实际点号和邻格。命令 `python3 braille_cells.py inspect examples/label-proofs.brf --page 1 --line 2 --cell 7` 返回数字指示符 `#`、U+283C、点 3-4-5-6；行宽为 9 格。

## 接口约定

| 命令 | 输入和输出 |
| --- | --- |
| `check [file] --width N --height N [--from brf\|unicode] [--json]` | 默认按每行 40 格、每页 25 行校验，可根据目标出版物调整。纯文本与 JSON 均给出一基页、行、格坐标。 |
| `inspect [file] --page N --line N --cell N [--from brf\|unicode] [--json]` | 返回指定格的 ASCII、Unicode 码位、凸点编号和左右最多四格的可读上下文。对缺失位置或不支持的目标格返回 1。 |
| `decode [file] [-o file]` | 0x20–0x5F 映射到 U+2800–U+283F，包括将 ASCII 空格转换为盲文空白格 U+2800。 |
| `encode [file] [-o file]` | 六点 Unicode 盲文转换为原始 ASCII 格；CR、LF、CRLF、FF 完整保留。 |

省略文件名或传 `-` 使用标准流。格式/版式错误状态为 1，参数与 I/O 错误为 2，成功为 0。转换遇到不支持的字符会给出第一处位置，既有目标文件保留原内容。成功时 `-o` 原子替换普通文件。特殊文件和循环链接会保留并报告 I/O 错误。输入和输出选择不同文件。

行尾关闭当前行；空行计一行，末尾行尾不额外造行。FF 结束当前页，相邻 FF 明确产生空页；未以 FF 结束的非空末页也计入物理页数。空文件为零页。JSON 中 `pages` 和 `form_feeds` 分别反映物理页数及显式页符量，`ends_with_form_feed` 可用于检查终止符；`cell_positions` 包括尾随空格。无效输入中的每个非控制字符或损坏的 UTF-8 字节暂占一个位置，便于修订后复查。请保持文件编辑器的 UTF-8 编码与换行形式。

## 验证

```sh
python3 -B -m unittest -v
python3 -B evidence/published_volumes.py
python3 -B evidence/published_volumes.py --lookups
```

第一条完全离线。第三条在两份出版物的末页末行检查指定单元，两种编码均返回相同点号。第二条取得固定摘要的公开文件，调用产品 CLI 保存并打开 Unicode 校样、比对 BRF 和 Unicode 版式、重新导出原文件。两份完整出版物共 129 页，回转结果均逐字节相等。Linux / Python 3.12.14 实测；硬件设备尚未实测。[真实出版物验证结果](evidence/v1-volumes.json) · [BANA 公开样本](https://brailleauthority.org/ipa-braille)

[设计与需求依据](DESIGN.md) · [迭代与验证记录](EVIDENCE.md)
