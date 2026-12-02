# 字节译判台 · Codec Verdict

老文本离开原系统后，双击能打开的往往有好几种译文。档案整理者可以在本地对照候选、查看支持或反对首选的字节段，再把选定译文单独存成 UTF-8。项目负责人为批次 68f0cdf3 的 P15。Python 3.9+，仅标准库，随附语料与训练好的计数模型；无需网络、GPU 或 API 密钥。

## 先看一张丢失编码的俄文记录

在本目录运行。Windows 可把命令中的 `python3` 换为 `py -3`。

```sh
python3 cli.py inspect examples/archive-note.bin
python3 cli.py inspect examples/ledger-ascii.txt --json
python3 cli.py export examples/archive-note.bin --encoding cp1251 --output recovered.txt
```

首个样本取自随附 GnuPG 俄语目录，原句为「Записи журнала аудита отсутствуют.」（没有审计日志条目）。CP1251 与 KOI8-R 都能严格解码；在此文件中，前者平均每字节比后者少用约 7.51 bit 表示。区间 `[16,32)` 为原文件从第 16 字节起的 16 个字节，合计为首选增加约 134.73 bit 优势。CLI 同时列出其他可读译文，以及严格解码失败的首个字节位置。[实际终端输出](evidence/demo.txt)

`decided` 表示某个受测编码给出的译文领先，`equivalent` 表示多个标签给出完全相同的领先 Unicode 全文，`signature` 表示 BOM 与全文解码一致。遇到 `review` 应核对原软件、备份或语言背景再导出。预览最多 100 个字符，控制符等转义显示；人工导出读取整份输入，严格解码、写入新文件，已有目标将触发错误。每份输入上限 65,536 字节，超限显式报错。

## 模型怎样得出判断

训练任务面向法语、俄语、日语、简体中文软件消息。各语言都有 UTF-8 模型，法语另训 CP1252、ISO-8859-1，俄语另训 CP1251、KOI8-R，日语另训 Shift_JIS、EUC-JP，简中另训 GBK，共 11 个语言与编码组合、8 种无签名编码。UTF-8/16/32 BOM 走独立的严格解码通道。文中「语言」指最佳训练列的语种，不构成语言鉴定。

对每条训练消息严格重编码，无法表示的整条跳过。统计一元、二元和三元字节计数，各消息单独起始。零阶用均匀先验每字节加 0.5；一字节历史用 8 个低阶伪计数，两字节历史用 12 个。每一步的条件分布均归一化。给定一份输入，排序分数是全篇负对数概率之和除以字节数，单位 bit/B，越小越好。每份相同 Unicode 全文在竞争表只占一行，取该组最佳模型评分。局部证据用同一对获胜模型逐字节求差，保留支持首选的强区段以及存在时最强的反向区段，窗口含跨边界的上下文。分数无概率置信度含义。

空文件、非法 BOM、含异常控制字符、少于 12 字节或少于 3 个高位字节、最佳成本超过 7.4 bit/B、两个不同译文差距低于 0.25 bit/B 时进入复核。纯 ASCII 可在支持的无签名编码间共享，优先报告等价。门槛为保守启发式。输入一个人为指定的候选时，导出不会自动修正乱码或替换坏字节。

## 数据、需求与参照

为模拟标签遗失，使用真实软件的人工翻译，配对编码由标准库生成。原始消息媒体是本机 Debian 13 的四组 GNU gettext MO 目录，随库保存 2,262 条译文及对应英文键。训练取 GTK 3 与 Inkscape 共 1,862 条；开发检查取 GLib 160 条；最终留出取 GnuPG 240 条。先按整个软件项目固定划分，再按英文键 SHA-256 顺序挑选，跨项目去重原文键及译文。验证集不更新权重。各原始目录 SHA-256、软件包精确版本和来源见[采集清单](corpus/manifest.json)，可用的本地复采器见 [harvest.py](harvest.py)。

| 目录 | 数据及原始许可依据 |
|---|---|
| GTK 3 | 跨平台控件消息。由 GTK 和各语种翻译团队贡献。[上游](https://gitlab.gnome.org/GNOME/gtk/-/tree/gtk-3-24/po) · [发行署名与许可](corpus/licenses/libgtk-3-common.txt) |
| Inkscape | 图形编辑操作说明。[上游](https://gitlab.com/inkscape/inkscape/-/tree/master/po) · [发行署名与许可](corpus/licenses/inkscape.txt) |
| GLib | 桌面底层库的诊断文字。[上游](https://gitlab.gnome.org/GNOME/glib/-/tree/main/po) · [发行署名与许可](corpus/licenses/libglib2.0-data.txt) |
| GnuPG | 命令行软件翻译。[上游](https://github.com/gpg/gnupg/tree/master/po) · [发行署名与许可](corpus/licenses/gnupg-l10n.txt) |

语料摘录为可编辑 UTF-8 JSONL。英文上下文键保持原值。随附各包完整 Debian 著作权声明、GPL 与 LGPL 许可文本。演示用俄语文件是该留出译文的编码转换。项目不包含用户文件或抓取日志。

**需求依据。** Python Unicode HOWTO 指出缺少外部信息时很难可靠确定编码，若干单字节编码接受任意字节；WHATWG 在编码标准中专门处理遗留标签与覆盖标签的规则。它们说明档案导入中需要呈现竞争、等价性与上下文。需求证据来自公开技术规范与工具实践，未开展用户访谈。[Python Unicode HOWTO](https://docs.python.org/3/howto/unicode.html#reading-and-writing-unicode-data) · [WHATWG Encoding](https://encoding.spec.whatwg.org/)

| 本机运行的参照 | 观察及本项目取舍 |
|---|---|
| chardet 5.2.0 | 俄文样本返回 windows-1251 和置信值 0.99。借鉴候选判定，引入可重训的成本分差与证据位置。[项目](https://chardet.readthedocs.io/) |
| charset-normalizer 3.4.2 | 同一文件列出 cp1251、cp1253、koi8_r 等候选。借鉴候选阅读，合并产生相同全文的标签。[项目](https://charset-normalizer.readthedocs.io/) |
| file 5.46 | 同一文件的 MIME 编码输出 iso-8859-1，ASCII 文件输出 us-ascii。借鉴格式快速识别，以严格解码和字符模型进一步区分。[项目](https://www.darwinsys.com/file/) |

[三个参照的实测记录](evidence/references.txt)

## 重训、验证与反例

```sh
python3 cli.py train --output rebuilt.gz
python3 cli.py inspect examples/archive-note.bin --model rebuilt.gz
python3 evaluate.py --split dev
python3 evaluate.py --split test --model rebuilt.gz --json
python3 evaluate.py --split test --order 1
python3 -m unittest -v
python3 benchmark.py
```

最后一个成本命令使用 Unix 资源统计，推断与测试本身可跨平台运行。研究假设是同一条消息可被多个编码严格解码时，平滑统计模型能改善首选译文；若跨来源留出表现不优于「固定顺序取首个可解码候选」则该假设在此试验失去支持。独立变量为模型阶数及编码方式，按恢复的 Unicode 全文评价，并同时报告弃判和等价。每条译文按各自语言可无损往返的编码生成变体；变体共享内容，不能视为互相独立的真实档案件。严格优先顺序见 [evaluate.py](evaluate.py)。

| GnuPG 留出，660 个编码变体 | 严格首选基线 | 平滑一元 | 平滑三元 |
|---|---:|---:|---:|
| 排名第一的译文完全正确 | 360 | 660 | 660 |
| 按本项目的门槛受理 | — | 544 | 556 |
| 受理且译文完全正确 | — | 544 | 556 |

三元模型的受理覆盖为 84.2%，其中 46 例保留等价编码集合，104 例要求复核。此样本只支持「相对严格解码基线有提升」及「三元在相同门槛下多受理 12 例」，不能据此推及所有自然文本或判断三元比一元排名更准。详见[开发集](evidence/dev.json)、[逐编码汇总和所有复核样本](evidence/holdout.json)、[一元对照](evidence/unigram.json)。

**失败与成本。** 本问题没有普适的字节唯一解。主题限于软件翻译；文学、二进制、截断、混合编码、稀有字符及未支持语言都可能造成误报。V1 已观察到 80 个重复 FF 字节被误判作 CP1251 异常重复俄语文本；故结果不得直接批量覆写档案。当前没有检测混合编码边界或修复历史多次转码的承诺。评分时间与字节数和候选个数乘积成正比，保留逐字节成本用于局部证据；模型实体、训练与留出成本见[本机运行记录](evidence/cost.json)。

## 版本与验收

- V0 独立试验在 GLib 俄文中构造同时可被 CP1251 与 KOI8-R 严格读取的字节串。两个训练源的平滑三元模型在 73 个可比变体中首选正确 73 次。[验证程序](pilot.py) · [原始结果](evidence/v0.txt)
- V1 提供可重建模型、来源独立的开发及留出集、全篇译文分组、局部证据、严格人工导出与终端/JSON 双输出。十项测试覆盖平滑归一、数据分区、重训与产物一致、签名、等价、弃判、证据偏移和防覆盖。[测试实录](evidence/tests-v1.txt)

核心实现见 [model.py](model.py)、[verdict.py](verdict.py) 和 [cli.py](cli.py)。验收路径为重训、用新权重打开示例、对照留出报告并导出可重新打开的 UTF-8 文件；难点是保持等价标签与不同译文的竞争关系可核实。
