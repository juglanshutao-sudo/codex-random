# 索引页码校样 · Locator Galley

本项目 V3 已通过独立复验。[审查报告与受审版本](REVIEW.md)

收到一本书的 LaTeX 索引校样时，编辑会看到一个页码范围，却看不到哪些原始记录触发了它。把书稿生成的 UTF-8 文件交给这个命令，可以按词条查到印出的定位符、起止记录、同页异体、范围内独立排印的页码和需要返修的行。

本例中，第 4、6、8 行自动形成 **binding 1–3**。第 3、7 行显式开闭 **paper › grain**，其中第 5 行落在原有范围里。加上 `-r`，binding 展开为三个页码，grain 仍排成一个加粗范围。

## 运行

需要 Python 3.10+ 与 PATH 中的 TeX Live `makeindex`。实测 Linux、Python 3.12.14、MakeIndex 2.17（TeX Live 2025/dev）。没有 Python 第三方依赖，运行和测试均可离线。

~~~bash
python3 galley.py examples/book.idx
python3 galley.py -r examples/book.idx
python3 galley.py examples/book.idx --json -o proof.json
python3 -m unittest discover -s tests -v
~~~

[打开这本书的校样](examples/proof.txt) · [关闭自动合并](examples/proof-no-implicit.txt) · [原始输入](examples/book.idx) · [可复查 JSON](examples/proof.json)

`-o` 先写临时文件，再原子替换目标。用 `--strict` 批量校样时，返回值 0 表示成功且无诊断，1 表示已写校样且有待处理项，2 表示命令失败。输入文件保持可继续校改。可选依赖 `pdflatex` 可重做书稿样例。

~~~bash
mkdir -p /tmp/galley-book
pdflatex -no-shell-escape -halt-on-error -output-directory=/tmp/galley-book examples/book.tex
diff examples/book.idx /tmp/galley-book/book.idx
~~~

## 一次返修

先运行 `python3 galley.py --strict examples/corrections-before.idx`。第 2 行缺右花括号，第 3 行在粗体范围内要求斜体，第 4 行结束标记用了不同封装，第 5 行有多余的闭合标记。仍能定位到本次原生输出的其余四行。编辑修复原文后重新编译，或用对应的修订样例复查。

~~~bash
python3 galley.py --strict examples/corrections-after.idx
~~~

[修订前](examples/corrections-before.txt) · [修订后](examples/corrections-after.txt) · [TeX 源稿](examples/book.tex)

## 机制与证据

1. 逐行切出两个 TeX 参数。嵌套花括号、引号字面字符及反斜杠影响扫描。保留每一层排序键、显示键和原始行号。花括号确定参数边界，MakeIndex 在参数内部仍识别未引号转义的 `!`、`@`、`|`。
2. 同一台机器先用五种页码测出无样式模式的实际类型顺序，再为原生 MakeIndex 提供只标记字段边界并保持该顺序的输出样式。默认模式和 `-r` 均从本地排版引擎取实际页段和诊断。另一趟给每行一个唯一封装，恢复词条内的页码顺序。另一次使用原排序键与唯一组号建立排印顺序，即使两条目的显示文本和定位符都相同，也能回到各自的源行。
3. 用这个顺序配对显式起止，拆分类型切换，保留样式冲突产生的单独定位符，把相邻自动并入的页和实际开闭行区分开。校样按照本机 MakeIndex 的实际排印顺序，便于与纸样逐项对读。
4. JSON 带 UTF-8 内容的 SHA-256、引擎版本、合并开关。每个定位符的 `first_lines`、`last_lines` 指印出的端点，`anchors` 指实际标记，`lines` 指归属于它的输入证据。显式范围未标记的中间页不会虚构输入记录。`records` 保留页码类别、原始页码和封装。`display: null` 表示用排序键显示。

## 来由与参照

- 2020-01-02，Ulrich Scholz 用 MakeIndex 2.15 做实际索引，提出要把连续的 5–7 显示为逐页列表；回答给出 `-r`。原问中的短句为 “How to disable such ranges and show a list of page numbers instead (5, 6, 7)?” 这里给两种模式增加页段形成证据。[原问题与回答](https://tex.stackexchange.com/questions/522728/how-to-disable-ranges-with-makeindex-instead-showing-list-of-pages)
- CTAN 发行包同时保存原始 `.idx`、预期输出及警告。这里也保留两组未经解释器加工的原生输出和转录，可逐词条比较。随附样例为原创，覆盖的规模小于 CTAN 的历史回归库。[CTAN 发行说明与测试目录](https://ctan.org/tex-archive/indexing/makeindex?lang=en)
- Lamport 在 1987 年的使用说明中区分范围未闭合、额外开标记、范围内封装不一致、同页冲突。工具在保留原生告警的同时给出所涉源行与范围。需要编辑判断作者是否真的打算将两种格式印在同页。[Lamport，第 3 节](https://ntg.nl/literatuur/lamport/makeindex.pdf#page=8)
- 手册的特殊效果示例给出粗体范围、夹入异体及罗马/阿拉伯切换。另以已安装二进制探测其页码次序，避免有无样式时的默认差异。页码类型判断参考 TeX Live 的上下文规则。[makeindex(1)](https://man.archlinux.org/man/extra/texlive-doc/makeindex.1.en) · [TeX Live 扫描器](https://github.com/TeX-Live/texlive-source/blob/trunk/texk/makeindexk/scanid.c)

## 范围与复验

适用一行一条的默认 `\indexentry`、三级层次、各级 `sort@display`、默认引号、样式、罗马/阿拉伯/字母与复合页码。正文 TeX 不会执行。自定义输入样式、跨行指令、文化排序、跨版本输出逐字节复刻及反查正文 .tex 行超出本次范围。源码行指生成的 .idx 行。带交叉引用的封装以原生文本显示，实际 TeX 宏定义决定最后印刷效果。

- V0 先用 31 行原始记录询问困难边界，保留 `evidence/v0/probe.py`、两份 .ind 和 .ilg。发现显式范围会吸收相邻页，关掉隐式合并后仍会跨未标记的中间页成段。此阶段只有原生结果，没有逐行归因。
- V1 实现键扫描、原生字段投影、类型顺序校准、来源账本、文本和 JSON 导出以及输入修订。7 页 LaTeX 书稿实际生成 12 行 .idx。8 项测试通过，含两模式逐项对照、同名显示键、错误恢复、重新打开保存结果。测试输出在 `evidence/session/v1-tests.txt`。独立审查关注同页多对标记、复合页及真实端点和显式端点的区别。

- V2 修复首轮独立审查 LG-01。原生可排印的排版命令会被 V1 当成反斜线换行转义，导致整份校样无法生成。统一字段读取器保留字面命令，同时剥离真实折行。保留原命令三行复现、修复前后输出、400 个间隔页的折行测试及可重建 V2 的补丁。9 项测试通过。V2 暂仍按录入顺序阅读。[V2 证据](evidence/v2/)
- V3 处理 LG-02。排序探针用原词条键在本机引擎中进行排印遍历，并回连唯一组号。排版名和所有页码都相同的两个词条也能处于各自的纸面顺序。26 次新生成的无样式 MakeIndex 对照覆盖两种模式和 12 种交错录入顺序，逐项比对排印序列与样式，同时检查每行证据出现次数。对照还暴露二页共用一个封装的情况，现以 JSON 的同一 `style_group` 保存该印刷关系。等值页码如 1 与 01 的输入行也保留。11 项回归与 26 次对照均通过。仍须独立复验本候选。[原生印版](evidence/v3/default.ind) · [校样](evidence/v3/proof.txt) · [差分结果](evidence/v3/differential.txt)

重做 V3 差分运行 `python3 -B evidence/v3/differential.py`。程序新建隔离目录，用没有样式参数的 MakeIndex 生成真实印版，再用单独的进程运行本工具。每次比较词条路径、纸面顺序、印出的定位符及证据行计数。样例与测试侧重默认书籍索引，未穷举自定义输入、操作系统或 TeX Live 版本。

负责人 P06，批次 20261202-f3af00c7。源码在 `galley.py`，验证在 `tests` 与 `evidence`，演示与编辑前后材料在 `examples`。原创代码、书稿和样例采用 MIT 许可。MakeIndex 随用户的 TeX 发行版提供，遵循其原许可证；外部文献及问答归相应权利人所有。
