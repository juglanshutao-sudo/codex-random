# P08 产品终评

2026-12-03 UTC，独立评审人 /root/review_practical。按 Git b0726defab1c04ebee88a45225553006b4fbb881 导出后在 Linux x86_64 重跑。本人未参与作品开发或修订。

**通过。** 最终版能指出不同原值生成相同标记，能找到不同 Unicode 原序列归一成同一 NFC 的情况，也能定位重复输入。

只看最终主样图，在 cs-station 的 1 和 5 两行都能找到 E1，组尾列出碰撞原值。查看重音样图，1、3 的 E1 与 2 的两次请求标签可分别识别；N1 说明和两行码位让校对者能分辨纸面近似的 é 来自不同原序列。此结果只代表屏幕查看样张。[主样图](../../evidence/specimen.png) · [重音样图](../../evidence/v3/accents.png)

Node 24.22.3、Python 3.12.14、Chromium 156.0.8078.79。项目目录执行 `node counter.mjs examples/press.json cs-station 1,5,5,9 --audit` 和 `node counter.mjs examples/accents.json cs-accent 1,2,3,2,4..7 --audit`。第一组 1、5、9 同标记，单独 5,5 仅列重复请求。第二组 E1 含 1、3，N1 区分起始 U+00E9 与 U+0065 U+0301。另用 Å、A＋组合圆圈、Å、Ⓐ、A、Å 独立复算，规范等价的前三种写法同组，Ⓐ 和 A 分开。9 项引擎测试及 5 项 CLI 测试通过。[独立复算脚本](final-check.py) · [复算输出](final-verification.txt)

使用 `python3 -B tests/browser_check.py --pdf /tmp/specimen.pdf` 及 `python3 -B tests/browser_check.py --pdf /tmp/accents.pdf examples/accents.json cs-accent 1,2,3,2,4..7` 重新渲染。原生 ListMarker 实测分别 30/30、8/8。Poppler 确认两份输出是单页 A4、标题含来源文件名，重音样本的标题还含样式名称。PDF 抽出的 E1、N1、请求次序与码位均可读。[运行记录](final-run.txt) · [重音样张抽取](final-accent-print.txt)

复验命令为 `python3 -B reviews/product/final-check.py`。视觉近似仍需人工检查，未测试实体印刷和其他浏览器。
