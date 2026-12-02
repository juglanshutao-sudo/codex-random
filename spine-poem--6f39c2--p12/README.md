# 字脊诗摺 · Spinefold

输入自己的英文散文和一个名字，从原文依序抽词。每行只将一个脊字大写。横读所得残句，竖读得到名字。NIGHTFALL 的两张印样中，同一个 T 在 50% 版落在 *jetty*，在 100% 版落在 *tugs*。

## 立即操作

直接打开 `index.html`；浏览器禁用本地文件时，在本目录运行 `python3 -m http.server 8000`，打开 `http://localhost:8000`。页面自带《低潮》英文原文。填入名字（例如 MARINA），设定每侧最多 0、1 或 2 个翼词，点 **Set the poem**。50%、100% 和 Compare 使用同一输入。点任意诗行即可展开原句和高亮词段，含重复词的真实词号。用 **Earlier / Later** 在能够贯穿整首诗的原词位置间移动。每版单独固定一个字的位置，改选另一行会替换原有固定点。**Print proof** 打印当前视图，Compare 分页打印。**Save text** 保存等宽 UTF-8 诗稿。

| 文件 | 内容 |
| --- | --- |
| [原文](examples/low-water.txt) | 自写的 6 句话，可替换 |
| [等宽诗稿](examples/nightfall.txt) | 这个来源的两种 NIGHTFALL |
| [改选首行的诗稿](examples/late-reading.txt) | 在 100% 版把 N 从第 3 词 on 移到第 12 词 leans |
| [A4 印样](evidence/nightfall.pdf) | 两张可直接打印的完整诗版 |
| [桌面实图](evidence/desktop.png) / [手机实图](evidence/mobile.png) | 浏览器操作结果 |
| [迭代与来源](ITERATIONS.md) | 对照实验、边界、设计及验收 |

## 批处理和溯源

需要 Node 18.3+，无需安装模块。输出写入标准输出，报错写入标准错误。

```sh
node cli.js examples/low-water.txt NIGHTFALL --wings 2
node cli.js examples/low-water.txt MARINA --rule 50 --json
node cli.js examples/low-water.txt NIGHTFALL --rule 100 --wings 2 --anchor 1:12:4
printf 'a bb b' | node cli.js - BB --rule 100 --wings 0
printf 'ink' | node cli.js - TIDE
```

可选 `--anchor 行号:词号:词内字符号` 的三个数全部从 1 开始。目标字必须符合该行脊字。若该位置令后续不可达，会标明固定锚点并输出首个无解行。

退出码 0 表示所选规则全部成功，1 表示至少一个名字无法拼完，2 表示参数、文件或输入无效。`--json` 保存原文、所有词位和各规则诗行。词号（word / first / last）从 1 开始，词内 offset 和原文 start / markAt / end 使用从 0 开始的 UTF-16 偏移；end 不含。可在 JavaScript 用 `source.slice(line.start,line.end)` 取回原段。`failedAt` 为首次没有可达状态的零基行号。

## 取词规则

50% 要求相邻两个脊字之间不得再出现后一个脊字。100% 同时排除前后两个脊字。两种规则均检查成诗的实际文本，含前词后缀、后词前缀与保留的翼词，被略去的原词不参与。每个脊字占一个新词。词内连字符和撇号保留，其余分隔标点在诗中化作空格，原标点仍可在溯源中查看。开头结尾的翼词无相邻脊字约束。

算法逐层保留每一个可达锚点，扫描时对合法前词保留一个回指。最终从最早可达结束字回溯，稳定重现一条路径。为了留出可读的上下文，以相邻锚点中点分配翼词，从锚词向两侧连续取词，遇到禁字即停。此策略通过前向、反向可达集合的交集可列出某一行的所有可行字位；默认不会穷举所有诗，也不判定作品的文学质量。

支持 1–32 个英文脊字，名字中的空格会合并。每篇 ≤24,000 UTF-16 单元、单词 ≤64 单元。诗版以英文等宽字形为目标；含异文字母的词可留作翼词，组合字与宽字的终端对齐取决于字体。原句显示按句点、问叹号或换行分段，缩写中可能提前断句。

## 验收命令

```sh
python3 -B tests/risk.py
python3 -B -m unittest discover -s tests -v
python3 -B tests/browser_check.py /tmp/spinefold-proof
```

前两项仅需 Python 3.9+ 和 Node；浏览器验证另需 Python Playwright、PyMuPDF、Chromium（脚本中的本机路径为 /usr/bin/chromium）和本地回环连接，输出双尺寸截图和两页 PDF。产品不请求网络、不使用服务端。代码和示例散文为本项目原创，无第三方捆绑素材或字体，按本目录 [MIT 许可](LICENSE) 分发。
