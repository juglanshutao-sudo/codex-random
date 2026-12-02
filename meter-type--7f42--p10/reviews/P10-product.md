# P10 开口字样 · 独立产品与盲视觉审查

**复验通过。** 网页字体的开口轴、可安装 TTF、可重建母版和两页固定印刷样张均已独立检查。任务 `/root/review_visual/P10-product`，初审提交 `12b46fc448e30b37e9b42122dde7419ec4350637`，复验提交 `12a1abeed770ee5eb4c61e29286fd8cd2d101021`；测试位置 `/tmp/visual-7f42/meter-type--7f42--p10`。Linux x86_64、Python 3.12.14、Playwright 1.62.0、Chromium 156.0.8078.79、fontTools 4.61.1 和 FreeType 2.14.3。

## 先看图，再看源码

桌面与手机都把这套字的直线笔画、斜断口、蓝底放大的 8、文字框和开口滑块放在首屏，足以直接尝试打字。桌面图显示 045，手机为 069；无需了解字体术语即可由 Tight cut 和 Wide cut 判断方向。三个固定刻度的样张可作比较。手机导航收起了定位用的链接，比较行上的刻度标签较小。以上记录于打开说明、字库及脚本之前。

## 独立输入、文件重开与恢复

- 阅读 `src/alphabet.py`、`src/build.py`、`src/spacing.py`、页面脚本及样式。原字骨架定义切分位置，三个母版共享拓扑，网页通过自定义 APER 轴设置字形。独立 320×700 Chromium 中键入两行 `WAVE 48 → PIER 7` 与 `low / 08`，三行证明均更新。键盘 Home/End 得到 000/100，对同一预览区域的两次 PNG 哈希前缀分别为 `79c061d8eeaabab829`、`6922624091bfe95f22`。输入「測!」得到单字回退提示，换成空行则恢复默认。输入 29 次 W 加换行再加 Q 后，预览成为可聚焦滚动区，End 可滚到 342px。刷新回到 045 与默认字样，符合单页面使用说明。页面宽度为 320px，无页面异常。
- 在同一浏览器点击 Download font 与 Print specimen。实际下载 TTF 的 SHA-256 为 `da4f0326969761f955b63d506fdaaf6fc5e9855a0389c7fe7bdeb73769dabdbd`。fontTools 从下载文件读出 88 个 Unicode 映射、APER 0/45/100，实际实例化 0、45、73、100，数字 8 的轮廓坐标四个哈希互异。下载 PDF 的 SHA-256 为 `2f0cead45a010505e2173b7d110ceaa6b835b8ef106e8475596af68300823329`。用 PyMuPDF 重开得到两页 A4，每页 6 项字体资源，三种字样均为内嵌 TrueType；检查了第二页完整拉丁字符、数字、符号及 18pt 行的渲染。
- 在副本依次执行 `python tests/check.py`、`python tests/install.py`、`python tests/browser.py`，全部返回 0。分别验证重新构建字节相同、所有母版的轮廓及度量匹配、五个位置的计数器外部连通、隔离 Fontconfig 按族名命中、FreeType 能打开、四种屏宽上的 60 字符样本、真实下载及触控滑块。独立贯通脚本为 `python /tmp/visual-7f42/independent.py`，其中的第二部分只使用公开 UI、TTFont 和 PyMuPDF。
- 对照规范中的轴范围、默认及命名位置，与实际 fvar 的三组实例一致；在样张的 CSS 绑定上，四字符大写自定义轴与实际 TTF 相对应。[OpenType fvar 规范](https://learn.microsoft.com/en-us/typography/opentype/spec/fvar) · [MDN 字体变量属性](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/font-variation-settings)

## 发现和边界

初审低严重度的文案歧义，已关闭。在键入个人字样后点击 “Print specimen” 会下载固定的印刷样张。该行为符合 README，按钮若写成 “Download proof sheets” 可让人提前分辨固定输出。没有发现阻断打字、变轴或安装的缺陷。实测范围为 Linux、Chromium、FreeType 与 PDF 软件解码；未用纸张、刻字机、商业排版程序或实体手机验收。

## 修订版复验

`python /tmp/visual-7f42/12a1abeed7/prooflabel.py` 用本地 HTTP 在 390、1280 两种宽度各输入 TOWER 96，按无障碍名称定位并点击 “Download proof sheets”。两次均下载可重开的 2 页 PDF，摘要前缀均为 `2f0cead45a010505e217`。冻结仓库中的初版截图仍记录旧文案，此次结论来自修订版真实页面。另在新副本重跑 `python tests/browser.py` 和 `python tests/check.py` 均通过，原版字体实体和样张文件摘要相同。独立签署任务 `/root/review_visual/P10-product`。
