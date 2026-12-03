# P07 · 最终独立复验

独立复验 /root/review_practice，2026-12-03 UTC。最终提交 `9d6872e59f53c6e50d7563939e4ab05898e9f5e5`，Git 树 `95fc07b5c9ea65a8b6cccd868961ba64a3d2c440`。Linux 6.18.64 x86_64，Python 3.12.14。将逐文件核对过 Git blob 的版本复制到独立临时目录；通过 CLI 运行，再用 Python 标准库重新打开交付物。本文命令从项目目录运行。

## 行界、尾字与分支证据

用初评保存的 XML 原文件再跑 `python -B lapidary.py bar07.xml --out tail07`。争议正文为 `<lb n="3"/>C<hi rend="tall">Q<lb n="4"/>S</hi>V<lb n="5"/>W`。返回 1，diagnostics.tsv 给出 hi 的地址；重开两栏，第 3 行均为 `C⟪review⟫`，第 4 行 `⟪review⟫V`，第 5 行 `W`，未释内容和可定位尾字均已正确归行。第 2 行 `<choice><abbr>PR</abbr><expan>P<ex>rae</ex>R</expan></choice>` 在 marks.tsv 分为 abbr=PR、expan=PraeR、ex=rae，原证据拼接问题亦已改正。另运行 `python -B lapidary.py examples/review-crossing.xml --out amb07`，不相容的两个读法各含不同 lb，尾字 Y 被挂在标记为 ? 的待查行，下一确定行 9 的 Z 正常；总共 3 个诊断，返回 1。初评项关闭。

## 两件 I.Sicily 原始 XML

```sh
python -B lapidary.py examples/isicily/ISic000010.xml --list-editions
python -B lapidary.py examples/isicily/ISic000010.xml --edition-number 1 --out lat07
python -B lapidary.py examples/isicily/ISic000612.xml --out gr07
python -B -m unittest discover -s tests
```

第一件的两个无 xml:id 版本在清单上明确列为 1/primary/#TA/XML 第 185 行，以及 2/simple-lemmatized/#RC/第 193 行。选第一版，校样第 2 行 M 与 M(arcus) 投影正确，间隔点在 marks.tsv 有 g 来源。手工无效选择编号 3 返回 2，未创建输出目录。第二件第 8 行的一字缺损在两栏保留低确定度，marks.tsv 也保留该 gap 证据。

独立用 xml.etree.ElementTree 找到两份文档的第一个 TEI edition，计数其中 lb，分别为 4 和 9；两套 lines.tsv 的记录数相同。重新打开两份 proof.txt，SHA-256 分别为 `54150337d86e882a51b60f945b40d8737909416e0337205e6b4364bb5d1d4642`、`398a79d3d190a58d7d81cec184941f8c35ef96b49fef8dadce9bed5adb4e982d`。作者套件 20/20 通过。公开样本验证的是对原 XML 已编码释读的投影，本次未对石刻影像重新判读。[I.Sicily 档案 10](https://doi.org/10.5281/zenodo.4333755) · [I.Sicily 档案 612](https://doi.org/10.5281/zenodo.4338085)
