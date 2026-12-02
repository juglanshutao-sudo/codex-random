# Meter Type · 开口字样

一套可安装的原创可变模板展示字体。使用者可在同一行标牌文字上扩大刻口，观察黑色笔画如何让出连接字腔的纸桥。字库含 26 个拉丁大写字母、10 个数字、24 个标点和标志（含左右箭头），另有空格与缺字框。输入小写会显示相应的大写字形。

**字体**　[MeterType-Variable.ttf](fonts/MeterType-Variable.ttf)  
**印刷样张**　[两页 A4 PDF](proofs/Meter-Type-Proofs.pdf)  
**在线字样入口**　[index.html](index.html)

![开口字样交互字样册](evidence/desktop.png)

## 安装与使用

保存 TTF 文件，在桌面系统的字体管理器打开并安装，再在支持可变字体的排版程序里选择 **Meter Type**。轴标记为 `APER`，数值为 0–100。Scribe (0) 是窄切口，Gauge (45) 是默认，Vent (100) 是宽切口。没有自定义轴控件时，可直接使用 [masters](masters) 中任一对应的静态 TTF。安装时任选可变版或静态版，避免同名字体冲突。

字样册依赖同目录下的字库、CSS 和 JavaScript，无需构建。进入本项目目录并启动本地服务器，用浏览器打开 `http://localhost:8000/`。

```sh
python -m http.server 8000 --bind 127.0.0.1
```

输入两行“BAY 08”和“NORTH”，然后拖至 100，可在实时字样与放大的 8 上读到相同的切口变化。下方三组静态对照保留其命名轴位置。标牌以外字符会提示使用系统回退。下载字体可在其他软件排版，PDF 提供内嵌轮廓的纸面比较与完整字符表。长输入会自动缩至预览区可用高度；大量硬换行可以在聚焦预览区后滚动。网页版的输入仅在当前页面会话内使用。

## 如何画成

负责人为本批 P10。每个字形在 [alphabet.py](src/alphabet.py) 中以独立骨架、字宽、折点和切口位置绘制。字母 O 较宽，数字 0 带斜记号。I 有上下横杠，1 有入笔斜头。5 的上边是直角折杆，S 有双斜肩。G 的开口带水平横杠，6 有左斜上肩。字面高度 780/1000 em。21 个 GPOS 字偶调整处理 V、W、T 和 Y 的悬挑间距，PDF 使用相同的调整值。

[构建器](src/build.py) 按笔画两侧法线偏移，在折点相交，输出同序兼容轮廓。切口两端的斜面同向移动。在 130 单位的字面绘图网格中，名义切口从 4 到 22 单位。三套静态 TrueType 母版及其[设计空间](masters/MeterType.designspace)一并提供。可直接用字体编辑器修改母版，或更改骨架后重建。已有母版的修改可用 `fonttools varLib masters/MeterType.designspace -o MyMeter.ttf` 单独合成；运行下列完整构建会从骨架重新生成母版。

```sh
python -m pip install -r requirements.txt
python src/build.py
python src/proofs.py
python tests/check.py
python tests/browser.py
python tests/install.py
```

构建依赖 fontTools，制版还需要 ReportLab。Pillow/FreeType、NumPy、SciPy、PyMuPDF 用于验证。浏览器检查需要 Chromium 与 Playwright；可设置环境变量 `CHROMIUM` 指定 Chromium 可执行文件。检查使用本地静态服务器，核对浏览器下载内容与原件完全一致，并保存实际交互截图。`tests/install.py` 需要 Linux Fontconfig，在独立临时字体目录注册同一 TTF 并按族名匹配，随即用 FreeType 加载系统实际返回的路径。

## 设计取舍

| 方向 | 布局与操作 | 取舍 |
|---|---|---|
| 货运票据 | 狭长票根、套红编号、按联比对 | 票面行宽妨碍观察宽字和自定义长词。 |
| 出发时刻表 | 暗底亮字、按行列比对多个目的地 | 有利于读数字，易将字体误解为点阵显示器。 |
| 金属模板台 | 板材负形、叠放原板、突出实际切口 | 表面光影和纹理容易遮住最窄切口。 |
| 字厂样张册 | 纸白底、黑字大样、蓝底局部放大、细线分隔对照 | 选用。可随时看同一字样的整行轮廓和 8 上下两道开口。 |

与 Lead Type 的活字经营和字形回退审计相比，本作的输出是可供其他程序使用的原创字库。选择依据是制版和排印的创作价值，没有做外部需求调查。上述图形、字样与代码为本项目原创，无外部字体轮廓或素材。字体、母版、绘图字形源码采用 [SIL OFL 1.1](OFL.txt)。其余程序与版面采用 [CC0 1.0](LICENSE-code.txt)。PDF 的署名衬线及小字采用标准 PDF 字体。

## 参照、验证与边界

- OpenType 对标准化坐标及插值区间的定义用于实现三母版、默认位置和命名实例。当前提供一个轴，覆盖标牌所用字符。 [OpenType font variations](https://learn.microsoft.com/en-us/typography/opentype/spec/otvaroverview)
- fontTools 的 designspace 脚本示例用于建立位置与命名关系。这里交付原始骨架、兼容的 TTF 母版和 designspace。 [fontTools designspace](https://fonttools.readthedocs.io/en/latest/designspaceLib/scripting.html)
- MDN 的 CSS 实例用于把自定义轴数值绑定到真实文本，移动端滑块和键盘端点也使用同一字体。尚未实测其他浏览器及商业排版软件。 [CSS font-variation-settings](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/font-variation-settings)

实际采用 Codex Designer 自主创作分支的方法与 Wish 工具参考（2026-12-02 读取），比较四个方向，操作 Chromium，输出桌面与手机截图。样张按 A4 排版并检查 PDF 的实际渲染与嵌入字体。光栅孔隙检验描述特定字号和像素条件，实体纸、刀宽与油墨扩散会影响实际制版。没有以打印机或刻字机验证实物。

[迭代记录与验证路径](evidence/stages.md) · [FreeType 核验](evidence/v3-font.txt) · [浏览器核验](evidence/v3-browser.txt) · [临时安装核验](evidence/v3-install.txt) · [移动端截图](evidence/mobile.png)

[独立审查、发现的问题与复验](reviews/README.md)
