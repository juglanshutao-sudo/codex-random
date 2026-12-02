# 格签收藏柜 · Notch Cabinet

给桌游配件、图表图例或单色印刷件制作一组彼此可区分的纹样。点校样张选中一枚样签，改动 8×8 母格，查看同组纹样在旋转、平移、缩印后的最小差异，再导出带名称的 A4 矢量印版。

![在格签编辑器中编辑六枚样签](evidence/desktop.png)

## 运行与操作

在本目录启动静态服务器，然后在浏览器打开 http://127.0.0.1:8080/ 。运行无需构建、账户或远程服务。

```sh
python3 -m http.server 8080 --bind 127.0.0.1
```

1. 初始 **Field Studies** 包含六个原创纹理。点选校样张或 **Active specimen** 下拉框中的样本，点格翻转墨色。键盘用 Tab 进入母格、方向键移动，Space 或 Enter 翻格。**Rotate** 修改母格，检查器内的 **Quarter turns** 仅控制比较。
2. 用铅笔改名，用 **…** 新建、复制、移位或移除样本。每张纸容纳 2–9 枚。Undo / Redo 可撤回结构和绘制更改，快捷键为 Ctrl/Cmd+Z 和 Ctrl/Cmd+Shift+Z。
3. 在 **Similarity inspector** 选择每边 8、4、2 或 1 个采样像素。矩阵百分数越低表示形状在该设置下越接近。点任一矩阵格，复核两侧实际图像、旋转、环移以及第三幅逐格覆盖率差图。点 **Closest pair** 随每次编辑跟踪当前最近对。
4. **Save** 下载带稳定 ID、名称、设置、选中样本和固定比较对的 JSON。**Open** 可在另一浏览器重开。刷新会尝试恢复本机草稿。格式错误或损坏的项目会给出提示并保留现有内容。
5. **Export plate** 导出 297 × 210 mm 横向 SVG，含完整标签和角部裁切定位标记。用浏览器或矢量工具打开后以实际尺寸打印。选中框只在工作台上显示。

## 可复现的两种碰撞

用 **Open** 打开 [Orbit Proof](examples/orbit-proof.notch.json)。在 8×8 开启旋转和平移，选 S01 / S02。距离是 0%，其中 B 顺时针转 270° 并向右、向下各环移 3 格后重合。关闭两个选项后距离变为 37.5%。再开启两项，选 S03 / S04。宽条纹与棋盘在 8×8 距离 50%，改为 1×1 后都是 50% 覆盖率，距离 0%。改一格可打破密度相等。用于恢复初始界面的源文件为 [Field Studies](examples/field-studies.notch.json)。

## 计算约定

母格坐标向右、向下为正，顺时针绕正方形中心旋转后再周期平移。选择每边 s 个像素时，每个输出记录一个 (8/s)×(8/s) 整数块的墨格数。差异为两个格块墨量之差的绝对值，所有块之和除以 64 得到距离。在 8×8 上正好等于最小归一化汉明距离。矩阵按整百分点显示，见证显示至小数点后两位。差图着色深度与每块的覆盖率差成正比。

每种尺度单独求最优见证。开启平移时，B 枚举完整横纵周期，A 枚举一个采样块内的相位。A 再平移一个完整块只会共同平移输出，可由 B 的全周期枚举吸收。B 枚举相对转角；正方形像素的公共四分之一转仅重新排列差图。结果对交换 A、B 对称。相同覆盖数组只保留第一个变换。并列最小值按稳定的遍历顺序取代表，不表示相位唯一。完全不变换的比较可关闭两个选项。

## 使用依据与参照

| 参照 | 已公开的做法 | 本项目采用的取舍 |
|---|---|---|
| [W3C G111](https://www.w3.org/WAI/WCAG22/Techniques/general/G111) | 在颜色之外增加图案，测试去色后能否读出同一信息 | 把每类纹样连同名称排成可输出的样签；正式可读性仍需实际检查 |
| [Highcharts · Patterns and contrast](https://www.highcharts.com/docs/accessibility/patterns-and-contrast) | 图表应用以填充图案辅助类别区分 | 校样让同一母格重复铺展，全组并排，保持名称与图案关联 |
| [Matplotlib · Hatch style reference](https://matplotlib.org/stable/gallery/shapes_and_collections/hatch_style_reference.html) | 用角度、叠加和密度构造可复用填充 | 用户可编辑每一格并检查两枚花纹在低尺度是否退化；限定 8×8 |

[Board Game Arena 开发者 UX 指引，第 17 页](https://en.doc.boardgamearena.com/images/5/57/Guidelines_UX_new_compressed.pdf#page=17) 提供图标、纹理或形状辅助颜色的公开工作流依据。这些资料支持一种创作需求，未开展用户访谈或市场规模调查。

## 验证与交付物

Node.js 运行纯数学与模型测试。浏览器验证使用 Python 3、Playwright Python 包及 Chromium；可用 `--chromium /path/to/chromium` 指定可执行文件。测试用临时回环 HTTP 服务，需允许 Chromium 建立本地连接。省略 `--evidence` 时在临时目录运行，不修改交付物。

```sh
node tests/core.test.cjs --evidence
node tests/model.test.cjs
python3 tests/browser.py --evidence evidence
```

- [2,048 个穷举测试](evidence/v0-trials.csv) 和 [尺度见证反例](evidence/v0-witness.json) 对照独立枚举器，包含同构、纯色、周期和缩印退化。
- [实操项目](evidence/demo.notch.json) 与 [导出的 SVG](evidence/demo-plate.svg) 来自同一浏览器编辑、改名、排序和保存流程。新浏览器上下文重新打开文件，重新导出的全部项目字段相等。[浏览器运行记录](evidence/browser-run.json)
- [手机首屏](evidence/mobile.png)、[手机触摸编辑后](evidence/mobile-editor.png)、[1×1 碰撞见证](evidence/inspector.png) 来自实际 Chromium。桌面 1360×950，手机模拟视口 390×844，尚未实机或物理打印验证。
- 源码分为 `core.js` 的几何与距离、`model.js` 的示例及边界校验、`plate.js` 的矢量排版、`app.js` 的工作台交互。测试和阶段记录见 [STAGES](STAGES.md)。所有源码、图标、纹理和输出采用 [MIT](LICENSE)，不捆绑第三方字体或图像。

**边界**：软件只测量指定离散变换和采样约定中的图像距离。屏幕缩放、墨点扩张、传感器抗锯齿、纸张和观看条件都可能改变实际外观。没有真人识别率、触觉语义或无障碍认证结论。

## 全版缩印核验（V3）

在 **Scale audit** 点 **Run scale audit**，一次比较全版所有不重复的样本对和四个尺寸。每行给出最近距离、相同样本对数及其中在母格尺度仍可区分的对数。**Inspect scale loss** 打开这组缩印重样中原尺度差异最大的一对；没有缩印重样时可打开最近对。修改格子、纹样、名称或比较开关会清除旧报告。

**Save audit JSON** 将原始二值母格和变换设置随报告导出。每一对都有 8、4、2、1 四种尺度的距离分子与 5 个见证整数。分母固定为 64。A 的见证为 [右移, 下移]，B 为 [顺时针四分之一转数, 右移, 下移]。下列命令使用单独实现的 Python 反向采样与枚举算法，从导出的报告验算所有见证、最优距离、汇总和示例。无需安装 Python 第三方包。

```sh
python3 verify_report.py evidence/v3-orbit.scale-audit.json
python3 verify_report.py evidence/v3-edited.scale-audit.json
```

[修改前报告](evidence/v3-orbit.scale-audit.json) 包含 6 对、24 个见证。在 2×2、1×1 下各出现 1 个原尺度可区分的重样对。点 S04 左上角改一格后，两处重样都消失；S01/S02 的几何同构仍保留。[修改后报告](evidence/v3-edited.scale-audit.json) · [独立数值复核](evidence/v3-audit-check.json) · [桌面报告](evidence/v3-audit-desktop.png) · [手机报告](evidence/v3-audit-mobile.png)

印版标题最多 48 个 UTF-16 码元，样签名称最多 28 个。标题和样签按字形实际进宽与毫米空间定字号，保留完整可编辑文本。独立审查提出的 320 px 视口与最长宽字符回归可运行以下检查。[修复前数据](evidence/v2-before.json) · [修复后数据](evidence/v2-after.json) · [最长文本 SVG](evidence/v2-max-label-plate.svg)

```sh
python3 tests/layout.py
python3 tests/audit.py
```

[最终独立复验与首轮问题记录](reviews/README.md)
