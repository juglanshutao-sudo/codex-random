# 四线谱案 · Custos Desk

教师可以用这张谱案制作单声部方块谱视唱练习。点音节修改音群，变换谱号和行宽，逐音试听，在每行最右侧核对下一行起音的导音，然后把独立 SVG 给学生，把 JSON 留给下次编辑。

## 打开与体验

在本目录运行下列命令，然后打开 http://localhost:8120/ 。

```bash
python3 -m http.server 8120 --bind 127.0.0.1
```

浏览器本地完成编辑和合成，无构建步骤。内置原创短谱 [Lumen matutinum](examples/morning.json) 有 12 个音节、23 个音和两种谱号。选择第五个音节 `ti-`，将 `E4-F4 G4-F4` 改为 `E4-F4 A4-G4` 后按 Apply changes。Rehearse 从头依次发音，并指示正在响的音符。切换 Page setup 的谱宽和开头谱号，观察各音节及导音换位，播放顺序保持一致。

- Lyric syllable 接受用户手工切分的一段文本，连接下一音节时可自己加连字符。Add after 插入下一音节。键盘在谱上用左右箭头选择，Enter 打开歌词输入。
- Note groups 接受一个音或方向明确的两个音，如 `G4-F4 E4`。空格分组。一个音节最多 12 组，版面始终把整个音节放在同一行。选 New line 强制换行。Clef here 从本音节起换谱号，发生换号时自动起新行。
- 谱线从底到顶编号 1–4。本练习采用自然音 C3–B5、固定 C4 与 F4 两个谱号锚点、A4=440 Hz 和等时值。方块谱对应单音、上行二音与下行二音，超出四线时绘制加线。播放采用三角波提供音准参照。
- Open score 可重开 JSON，浏览器也会记住最近编辑。Save JSON 可保存超宽待修的草稿。Export SVG 保留标题、歌词、谱线和导音，单个音节过宽时会给出所需宽度并阻止印出残缺谱。当前范围未包含自动分词、变音、历史节奏符号、全套纽姆字形和 GABC 导入。

## 验证与样张

核心验证需要 Node.js 18+，原型需要 Python 3。浏览器复现另需 Python Playwright 与 Chromium；脚本在回环地址创建临时静态服务。

```bash
python3 v0/probe.py
node tests/core.mjs
python3 tests/browser.py --out /tmp/custos-v1-replay
```

[打印样张](evidence/v1/score.svg) · [可继续编辑的样张](evidence/v1/score.json) · [桌面操作](evidence/v1/desktop.png) · [窄屏乐谱](evidence/v1/mobile.png) · [窄屏编辑](evidence/v1/mobile-editor.png)

[阶段实测](STAGES.md) · [需求、参照、四个界面方案与素材来源](DESIGN.md)。谱面、符号路径、代码、文字和示例均为项目原创。浏览器使用系统可用字体。未打包外部曲谱、音频或字体。
