# 焰针图纸

在布孔上编排一行垂直长针。选择一张样谱，设置逐列升降的阶差、跨距和色带，读出每一针的起落孔及每种色线的正面跨格。适合在动针前试不同的布边与配色。网页可在离线电脑的本地服务器运行。

```sh
python -m http.server 8000
```

浏览器打开 `http://localhost:8000/`。选择「蓝湾层潮」，将布幅改为 24、布高改为 19，点「更新针谱」。切到「符号」，按针号或点击图中一针，核对起落孔。可把当前模式导出为独立 SVG 施工图、按列编排的针位 CSV，或保存工程 JSON 稍后继续。[试开工程](examples/valley.json) · [余烬山谷符号图](examples/valley.svg) · [逐针表](examples/valley.csv)

## 图纸约定

左侧第一列为 0，顶部孔为 0，纵向向下增加。每段从较小孔到较大孔。母行开始于所填孔位；一列完成后根据对应阶差向上或下移动，阶差列表循环。每个颜色带隔一个针长平移，超出布边时裁短。色带序号可为负，按余数回绕到色表。各列可构成非闭合阶差，下一周期将承接之前的位置。支持 4–96 列、4–96 格、跨 2–12 格；工程文件支持 2–12 个色带。界面可改现有色带的颜色。

CSV 的 thread 从 1 对应 T1；column、start_hole 和 end_hole 从 0 开始。edge=1 表示布边短针。front_span 为正面跨格数，实际线耗另含背线、张力、收尾与股数。换算正面长度时，将总跨格数除以每单位长度的布目。图纸给出整数孔位，尚无实物刺绣打样或纸张打印标定记录。

## 验证与研究

```sh
node tests/v0.mjs
node tests/verify.mjs
python tests/browser.py
```

最后一条使用 Playwright Python、系统 Chromium 和本地回环地址。可附加 `--save 截图目录`。[阶段记录](ITERATIONS.md) · [逐格覆盖验证](evidence/v1-check.json) · [桌面和小屏文件往返](evidence/v1-browser.json)

RSN Florentine stitch 的操作教程展示跨数根布线、分步升降的工作顺序，本作对应长针与阶差两个独立参数。[RSN Stitch Bank](https://rsnstitchbank.org/stitch/florentine-stitch)

V&A 的刺绣分类和 Florentine/Bargello 作品描述提供计数绣与垂直色带的历史语境。SVG、CSV 和施工符号把同一张原创谱分别呈现给看色和数孔的读者。[V&A](https://www.vam.ac.uk/articles/embroidery-styles-an-illustrated-guide)

莱顿纺织研究中心列出四线单元和变体。此处把默认跨四做成可改变的长度，并在布边逐针记下实际跨距。[TRC Leiden](https://trc-leiden.org/trc-needles/regional-traditions/europe-and-north-america/embroideries/florentine-work)

图样、配色、针线绘制、代码和实测截图均在项目内制作，按 [MIT](LICENSE) 许可。参考资料仅作研究。

「放大」局部查看细针，再按「全图」还原。导出的窄幅图纸会为标题与线色表保留独立页边；2–12 色的图例各自有符号。

## 把制作进度带回绣架

在图纸下选中当前针，点「标记已绣」。图中出现勾号，可以撤销；「下一未绣针」从当前针向后查找，达到布边时回到第一列。用「保存工程」下载含当前针号与已绣区间的版本 2 工程，重开时直接回到该针。较早版本 1 的图样仍能打开，起始进度为零；切换到其他样谱前先保存需要保留的工作。编辑参数会按列、起落孔与实际颜色保留仍一致的针，界面报告保留及移除数。[带有 7 针进度的示例](examples/in-progress.json)

施工 SVG 及坐标 CSV 始终是全图，适用于提前印制；JSON 负责记录已绣进度。保存之前的点选记录仅在当前页面内。样谱的前后针顺序用于定位，未对背线走向或最省用线作优化。

## 本次交付的复验依据

4 列窄谱能完整输出图例，施工进度可以按针勾选、撤销、存档和恢复。 受验版本 `9f6b8d5c7ece`。[visual 复验](../_lab/batches/20261202-7ab3684e07cb/reviews/P15/visual/V3.md) · [批次复现入口](../_lab/batches/20261202-7ab3684e07cb/README.md)
