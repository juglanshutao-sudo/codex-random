# 字体子集校样

发版前，把网站必须正确显示的短语交给 HarfBuzz，用原字体与候选子集各排一次。打开双列校样，查看第一个变化的文字区间、连字轮廓或标记位置，再根据退出码决定是否接受这份子集。

[打开 DejaVu Sans 多文字校样](evidence/v3/proof.html) · [逐字形结果](evidence/v3/report.json) · [手机截图](evidence/v3/screens/narrow.png)

## 用一对字体运行

需要 Python 3.10+、FontTools 和 HarfBuzz 动态库。开发环境使用 Python 3.12.14、fontTools 4.61.1、HarfBuzz 10.2.0。Debian 系统库为 `libharfbuzz0b`，Python 依赖见 requirements.txt。命令从本目录执行。

```sh
python -m pip install -r requirements.txt
python audit.py examples/source.ttf examples/equivalent.woff examples/phrases.tsv ./passed-proof
python audit.py examples/source.ttf examples/lost-liga.ttf examples/phrases.tsv ./liga-proof
```

第一条校样有 5 行通过，退出 0。第二条有 1 行阻断，退出 1，仍完整写出 `liga-proof/proof.html` 与 `report.json`。HTML 可离线打开，有差异筛选、键盘操作与成对轮廓图。输出目录必须是父目录中尚未使用的名称，输入或路径错误退出 2。程序先生成两个文件再一起交付；用新目录重跑便可比较历次记录。它只读原始字体与语料。

## 重做一次真实字库的发布检查

```sh
python -B release_study.py ./release-run
```

这条命令从随附的 DejaVu Sans 2.37 原版字库解包，读取 8 条拉丁文、阿拉伯文、希伯来文、希腊文与西里尔文案，通过 FontTools 生成四份 WOFF 并逐份运行校样。打开 `release-run/without-liga-marks/proof.html`，筛选差异并展开 “Office finder”。`ffi` 的逻辑区间为 [1, 4)，区间总前移从 0.96680 em 变为 0.98193 em；重音样文 `q́` 的第二个字形水平偏移从 −0.08057 em 变为 0。数值是在各自的首个受影响区间内实际测得。HTML 以近似小数显示，提示文本和 JSON 保留精确分数。

| 交付方案 | 字形数 | WOFF 字节 | 8 条中阻断 |
|---|---:|---:|---|
| 保留布局功能 | 70 | 9,332 | 0 |
| 删除 liga | 65 | 8,852 | 1，Office finder |
| 删除 mark、mkmk | 70 | 8,852 | 3，q́、阿拉伯文与希伯来文 |
| 同时删除上述三项 | 65 | 8,388 | 4，以上两组样文 |

保留功能的 WOFF 比原版 TTF（759,720 字节、6,253 字形）小，差额同时包含压缩与子集化的作用。再次删除功能只省 944 个字节，却改变了 4 行样文。同为 “Office finder” 而明确关闭 liga 的对照行在全部四次运行中通过。[发布样文](examples/release/checkout.tsv) · [四份报告摘要](evidence/v3/summary.json) · [独立 V1 复核记录](reviews/review_workflows.md)

## 换成产品样文

复制 [UTF-8 TSV](examples/phrases.tsv)，保留表头和制表符。每一行是一个已分好方向和文字系统的排印片段。混排段落请按 bidi run 依次拆行，保留要一起塑形的连字和附加符号。

| 列 | 写法 |
|---|---|
| id | 唯一名称，例如结账按钮或页脚品牌名 |
| text | 完整短语，保留空格和组合符，不自动正规化 |
| script / language | 四字母 ISO 15924 文字标签与语言，例如 Arab、ar |
| direction | ltr 或 rtl |
| features | 可留空以采用字体默认值，可写 liga=1,kern=0 |

按 `[起点,终点)` 标识原文中的 Unicode 码点区间。HarfBuzz 的单调字素簇可以合并多个字符。两边各自确定簇起点并取共同边界，因而左边一个 fi 和右边 f、i 会归入同一个比较区间。JSON 内每一侧按真实显示顺序记录 GID、簇、轮廓摘要、x/y 前移、x/y 偏移。数值是 em 的精确分数。两边任一侧产生 GID 0 都会阻断。多个原因可同时成立。

轮廓比较会展开复合字形与二次曲线隐式点，归一到 em，消除轮廓起点与轮廓排列顺序的影响。字体内编号只供诊断。图版来自实际塑形后的路径和定位，两列共用基线、视窗与尺度，无需浏览器安装这些字体。

## 验收记录

```sh
python pilot.py
python -m unittest -v
python validate.py
```

| 制备条件 | 实测结果 |
|---|---|
| 子集重编号并去掉未使用字形，TTF 与 WOFF 两种包装 | 5/5 行通过；fi 的 GID 从 10 变成 9 |
| 字体删除 liga | 仅 fi-on 阻断，首个区间 [0, 2)，fi-off 通过 |
| 删除重音符映射 | 仅 accent 阻断，指出 candidate_notdef 和 [0, 2) |
| 删除 mark 锚点查找 | 仅 accent 阻断，原因只有 offset |
| 删除阿拉伯文 init 形态查找 | 仅 joining 阻断，定位第一个逻辑字符 [0, 1) |

真实子集由工具从原创微字体生成。每种条件从公共 CLI 独立运行三次；同条件 JSON 的三个 SHA-256 一致。单元测试另查已有输出保护、无效参数、双边缺字、RTL 顺序、轮廓循环等价与 HTML 转义。可用 `python fixtures.py /tmp/proof-fonts` 重新制备样本。[原始探针](evidence/v0.json) · [18 次对照摘要](evidence/controls.json) · [阶段与视觉验收](STAGES.md)

## 需求依据与同类比较

- FontTools 的子集工具可按 Unicode、glyph 与布局 feature 取闭包。它负责生成子集，这里检查产品语料在实际交付字体上的塑形。[子集命令说明](https://fonttools.readthedocs.io/en/latest/subset/)
- HarfBuzz 的 hb-shape 可显示 GID、簇、前移和偏移，hb-view 可显示排印。这里让同一组语言和功能参数驱动两次整形，将 GID 重编号与真实几何差异区分。[HarfBuzz Utilities](https://harfbuzz.github.io/utilities.html)
- Google Fonts 的 glyphsets 项目将字符集合与语言支持检查联系起来。此处由发版人员给出产品短语，保留行号对应的测试身份。[glyphsets](https://github.com/googlefonts/glyphsets)
- Diffenator2 已面向广泛字体差异提供视觉报告。本项目聚焦同源原字库与发版子集，对指定短语给出可进入 CI 的二元结论及原文区间。[Diffenator2](https://github.com/googlefonts/diffenator2)

上述公开资料说明工具与工作流实际存在。减少字体发布者复核时间是产品假设，已做原创微字体对照与 DejaVu Sans 2.37 五种文字的发版演练，尚无人类发布人员试用。

## 边界与授权

范围为桌面静态单色 TrueType glyf；包含 WOFF 内的该轮廓类型。WOFF2 还需 FontTools 的 Brotli 解码器，本次验收只覆盖 TTF、WOFF。输入是单方向水平文字；字体回退、整段 bidi 算法、hinting、像素抗锯齿、可变轴、彩色及位图不在覆盖内。JSON 表示当前引擎与本批样文的结果；新增网站短语后需重跑。几何等价但路径分段方式改变仍可能需要人工核查。

源码与原创微字体采用 MIT 许可，见 LICENSE。DejaVu Sans 2.37 来自 Debian fonts-dejavu-core，原始 TTF 按字节 gzip 保存；其版权、商标及许可全文随素材附上。派生子集采用 Glyph Proof Release Study 名称。[DejaVu 许可](examples/release/DejaVu-LICENSE.txt) · [字体项目](https://dejavu-fonts.github.io/)

FontTools 使用 MIT，HarfBuzz 采用其项目的宽松许可证；二者为外部依赖。可选的截图复验使用 Playwright（Apache-2.0）及系统 Chromium，两者均未随包分发。原创微字体测试与多文字发布演练均可在本地运行。
