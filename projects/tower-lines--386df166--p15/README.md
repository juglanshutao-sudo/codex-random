# Tower Lines · 钟序蓝线谱

从一行位记法排出整套钟序，检查是否撞行，再为任意一口钟打印排练谱。Python 3.9+ 标准库，离线运行。

```sh
python tower.py 6 'x16x16x16,12' --title 'Plain Bob Minor' --bell 2
python tower.py 6 'x16x16x16,12' --title 'Plain Bob Minor' --bell 2 --format html > practice.html
python tower.py 4 'xx14' --leads 1 --format json
python -m unittest discover -s tests -v
```

打开 [Plain Bob Minor 全段排练谱](editions/plain-bob-minor.html)，或 [两页 A4 PDF](editions/plain-bob-minor.pdf)，浏览器打印选 A4 横向，关闭浏览器附加的页眉页脚。下行数字是从先响到后响的钟号。蓝线追踪选定的钟，每列从上向下读，再到右列。相邻段重复印出交接行，真值只按实际变序计算。第 0 行是起始 rounds，终点恰回起始行允许一次；若先出现其他重复，证书给出同一行及其两个变序号。本文的“真”指这一段至多一次遍历的逐行无重复检验，不涵盖多 extent 作曲规则。

## 记法

支持 2–12 钟；位次 10、11、12 写作 0、E、T；`--bell 10` 跟第十口钟。x、X 或连字符表示偶数钟全部相邻换位，含连字符的参数可写 `python tower.py 6 -- -16-12`（其他选项放在 `--` 前）。位数组内保持位置，其他相邻配对互换，仅补可推断的两端位置。小数点分隔相邻数字变序。逗号让两侧分别镜像，各自的中心只出现一次，无逗号时逐字展开。此版处理相邻换位的 plain methods。支持用单个变序替换指定 lead 的末变。跳位与 MicroSIRIL 前缀超出本语法。

未给 `--leads` 时反复应用同一 lead，首次在完整 lead 末回到 rounds 时收束。给出 `--leads N` 可检验指定长度，允许未闭合。所有输出共享变序号。JSON 的 `rows[i]` 就是第 i 变后的行，`first_repeat` 为首个重复见证或 null。假段也是一个可交付的谱，CLI 正常返回 0；参数有误返回 2。单次最多 100,000 变。

## 编写带调用的段落

```sh
python tower.py 6 'x16x16x16,12' --leads 6 --call 2:14 --call 3:1234 --call 5:14 --call 6:1234 --bell 3 --title 'Turn at the Quay'
```

段号从 1 起，`--call 2:14` 会将第 2 段的最后一变（此例为第 24 变）换成 14。调用需要明确的 `--leads`，一段至多一次替换。JSON 中 `expanded` 是原始 lead 全部位记法，`calls` 是例外段号与实际末变。谱头的 place bell 给出该钟在本段两端的位次；下一段从前段的末位接起。上述六段在第 72 变回到 rounds。[两页 PDF 排练谱](editions/turn-at-the-quay.pdf) · [逐变证书](examples/turn-at-the-quay.json)

## 谱例与来源

Plain Bob Minor 是至少 1733 年已有演出记录的传统方法。这里采用公开位记法，所有行、线段、HTML 排版和图均由本程序独立生成。[方法资料](https://rsw.me.uk/blueline/methods/view/Plain_Bob_Minor)

[原创排练练习与答案](examples/workshop.md)提供可复用的假段和教材授权。[研究及各阶段证据](evidence/research.md)记录教学需求、记法标准和实例核对。
