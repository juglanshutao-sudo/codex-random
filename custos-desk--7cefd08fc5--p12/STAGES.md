# 阶段记录

## V0 · 两行移谱号

先将手算的两行 C2 / F3 练习写成独立 Python 原型。第一行的实际音为 C4、D4、B3，第二行从 E4 进入。两套谱号读 E4 应得到不同半格。执行 `python3 v0/probe.py`，第一行得到 2、3、1，导音 4；第二行得到 3、2、1，末行没有导音。可运行原型保留在 v0/，实测输出见 [v0.json](evidence/v0.json)。原型只接受指定的两行；下阶段增加自动排版、编辑与发声。

## V1 · 谱页、编辑和回听

core.mjs 按音节求包围宽度，字宽与音群宽度取大者，并为谱号、导音预留空间。engrave.mjs 在每行的有效谱号下换算谱位、加线、符头和下一行首音。app.mjs 的播放使用绝对音高事件；播放时用音频时钟同步单个符头。打开已保存的练习可重放或继续修订。

2026-12-02 执行 README 的三条验证命令。核心测试分别按 200、340、680 单位排为 3、2、2 行，六个预期 MIDI 音值均为 60、62、59、64、62、60。C2 改为 C3 后，E4 导音从 4 移至 6。对长歌词、错误音组、特殊字符矢量输出作反例检查。[逐行原始输出](evidence/v1-core.txt)

Chromium 实际选择第五音节、更改行宽、改 C3、改音试听与停止、保存 SVG 与 JSON、插入音节、重新导入并刷新。破损导入保留原谱；超宽音节阻止 SVG。390 像素窗口可在谱上用方向键选择、跳往编辑、提交带变音符的歌词。离线 Web Audio 用同一合成函数发出 A4，300 毫秒内测得 440 Hz、峰值 0.15851；该测试检查波形，没有测量物理扬声器。[浏览器实测](evidence/v1-browser.json)

已打开核看桌面及窄屏操作截图：桌面 440 单位固定谱面居中，右侧第五音节与选区一致；窄屏按实际可用 342 单位断行，所选音节保留焦点框，工具栏有编辑跳转。紧接强制换行时贪心算法可能留下只含一个音节的短行。当前试听为等时值。供 V3 深化的已核对缺口是把教师定稿送入 Gregorio 的 GABC 交换，需对不能表达的输入显式报错，并实测外部编译边界。

## V2 · 独立审查修复（2026-12-03）

评审 E 的两个例子已分别用同一浏览器脚本在改动前后执行。300 单位页宽，60 个 W，导出物独立打开后读取文字真实边界；最右侧从 1430.18 收回到 273.96，分为 6 行，60 个字均保留。现在按实际字宽与字素折行，长词可在字素间换行，SVG 总高随之扩展。同一测试输入 H4 再选宽度 440。原来带错误的文本被替换为 C4-D4；现在 H4 与焦点均保留，纸上仍显示上一份有效谱，宽度回退为 300，就地更正 D4-E4 后正常更新。超宽音节继续阻止矢量导出。[改前记录](evidence/v2/before.json) · [改后记录](evidence/v2/after.json) · [独立 SVG](evidence/v2/after/long-title.svg) · [V2 源码摘要](evidence/v2/source.sha256)

复验使用 `python3 tests/review.py --out /tmp/custos-review`。原始 V1 截图、输出与 V0 原型仍在相应目录。

## V3 · 双向 GABC 交换与实编译（2026-12-03）

V1 仅能用专有 JSON 继续编辑，SVG 给学生阅读。V3 能打开手写 GABC，把乐谱转换为可校订的音名，再按实际排版导回。实现按 GABC 四线谱图例固定 d 为底线；跨行换号时要先以旧谱号写出导音，下一行才切换到新谱号。不同音群用斜杠分开，词内音节相接。用显式导音配合抑制自动重复导音的换行，避免外部系统把换号后的谱位误认为前行谱位。[GABC 基础图例和词界规则](https://gregorio-project.github.io/gabc/index.html) · [行末与导音规则](https://gregorio-project.github.io/gabc/details.html)

先手写 `(c2) Lu(fg)men(ez) (f3) no(gf)vum(e) (::)`，按教本独立记录 MIDI 序列 60、62、59、64、62、60，再导入本项目、导出、交给真实 Gregorio 6.0.0 的 dump 和 gtex 两个输出器。解析结果依次为上行二音、单音、下行二音、单音；书写音位 f g e / g f e。旧谱号的 E4 导音为 h，外部 gtex 记录显式导音 10，新谱号的 E4 起音为 g。针对 300、440、680 单位各导一次原创练习；系统数 4、3、2，各自包含 23 个实际音、15 个音组。四个源文件共八次编译退出码均为 0，未产生诊断。八个拒绝用例覆盖未知谱头、跨度、超出 a–m、变体及错误导音。[实编译摘要](evidence/v3/compiler.json) · [往返结果](evidence/v3/compiler/roundtrip.json) · [原始转储](evidence/v3/compiler/two-clefs.dump)

实际运行 `python3 tests/gregorio.py --out /tmp/custos-gregorio`，新目录内生成 GABC、dump、gtex 和往返摘要。该步骤验证外部编译器的语义和排版指令；本机没有 GregorioTeX 样式包，未用 TeX 排成 PDF。另用 `python3 tests/browser.py --out /tmp/custos-browser` 在桌面导出 GABC、手机重新导入并核对回听音群；未知符号拒导且原谱完好，超界音位限制仅影响 GABC。桌面和窄屏实际截图已打开核看，右栏或手机底部同时呈现 SVG 和 GABC 两种输出。[实际下载的交换文件](evidence/v3/browser/exchange.gabc) · [浏览器记录](evidence/v3/browser.json) · [桌面](evidence/v3/browser/desktop.png) · [窄屏编辑](evidence/v3/browser/mobile-editor.png)
