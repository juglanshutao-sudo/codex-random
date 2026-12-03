# 四线谱案 · Custos Desk

教师可以用这张谱案制作单声部方块谱视唱练习。点音节修改音群，变换谱号和行宽，逐音试听，在每行最右侧核对下一行起音的导音，然后把独立 SVG 给学生，用 JSON 保留编辑设置，或与 Gregorio 交换 GABC。

## V3 打开与体验

在本目录运行下列命令，然后打开 http://localhost:8120/ 。

```bash
python3 -m http.server 8120 --bind 127.0.0.1
```

浏览器本地完成编辑和合成，无构建步骤。内置原创短谱 [Lumen matutinum](examples/morning.json) 有 12 个音节、23 个音和两种谱号。选择第五个音节 `ti-`，将 `E4-F4 G4-F4` 改为 `E4-F4 A4-G4` 后按 Apply changes。Rehearse 从头依次发音，并指示正在响的音符。切换 Page setup 的谱宽和开头谱号，观察各音节及导音换位，播放顺序保持一致。

- Lyric syllable 接受用户手工切分的一段文本，连接下一音节时可自己加连字符。Add after 插入下一音节。键盘在谱上用左右箭头选择，Enter 打开歌词输入。
- Note groups 接受一个音或方向明确的两个音，如 `G4-F4 E4`。空格分组。一个音节最多 12 组，版面始终把整个音节放在同一行。选 New line 强制换行。Clef here 从本音节起换谱号，发生换号时自动起新行。
- 谱线从底到顶编号 1–4。本练习采用自然音 C3–B5、固定 C4 与 F4 两个谱号锚点、A4=440 Hz 和等时值。方块谱对应单音、上行二音与下行二音，超出四线时绘制加线。播放采用三角波提供音准参照。
- Open score 可重开 JSON 或支持的 GABC，浏览器也会记住最近编辑。Save JSON 可保存超宽待修的草稿。Export SVG 保留标题、歌词、谱线和导音，单个音节过宽时会给出所需宽度并阻止印出残缺谱。当前范围未包含自动分词、变音、历史节奏符号、全套纽姆字形。

## 与 Gregorio 交换短谱

用 Open score 选择[手写双谱号练习](examples/two-clefs.gabc)，依次听到 C4、D4、B3、E4、D4、C4。Export GABC 会把当前预览的行末写入文件。再打开导出物，手工和自动换行都成为明确换行。GABC 记录音节、词界、单音与二音组、谱号及固定导音。界面宽度恢复为 Fit desk，要保留宽度请使用 JSON。可直接查看[从浏览器下载的 GABC](evidence/v3/browser/exchange.gabc) 和 [Gregorio 实编译的双谱号输出](evidence/v3/compiler/two-clefs.gtex)。

交换范围为单一 `name` 谱头、四线 C/F 谱号、`a…m` 音位、单音和二音组、斜杠分组、自然词界、手动换行和可选的末尾终止线。歌词中词内连字符由相邻音节自动还原。换谱号只在系统交界处进行；导出将各行末导音按出行谱号写实。谱位越界、与下一音不符的手写导音、超过五个音级的连写跨度、未知附注或不支持的标点会报告其位置或原因。可在本项目 JSON 中保留更宽音域或歌词，再按需要调整。完整 GABC 含有的装饰、变音、复杂纽姆和额外谱头请交由完整版 Gregorio 编辑。

## 验证与样张

核心验证需要 Node.js 18+，原型需要 Python 3。浏览器复现另需 Python Playwright 与 Chromium；浏览器主流程脚本在回环地址创建临时静态服务。外部编译复核还需安装 Gregorio CLI，实测版本为 6.0.0。

```bash
python3 v0/probe.py
node tests/core.mjs
python3 tests/review.py --out /tmp/custos-review
python3 tests/browser.py --out /tmp/custos-browser
python3 tests/gregorio.py --out /tmp/custos-gregorio
```

[打印样张](evidence/v3/browser/score.svg) · [可继续编辑的样张](evidence/v3/browser/score.json) · [桌面操作](evidence/v3/browser/desktop.png) · [窄屏乐谱](evidence/v3/browser/mobile.png) · [窄屏编辑](evidence/v3/browser/mobile-editor.png)

[阶段实测](STAGES.md) · [需求、参照、四个界面方案与素材来源](DESIGN.md)。谱面、符号路径、代码、文字和示例均为项目原创。浏览器使用系统可用字体。未打包外部曲谱、音频或字体。

[独立评审和终验记录](REVIEW.md)
