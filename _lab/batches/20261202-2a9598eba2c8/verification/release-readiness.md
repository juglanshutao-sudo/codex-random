# 本批体验入口复查

复查日期为 2026-12-03 UTC。范围为本批 16 个项目的 README、元数据、演示和引用的本地证据，以及本批立项、需求与设计资料。逐一检查 README 的本地链接，元数据中的入口、演示、证据、源文件清单及校验清单均可定位。网页回放与命令在各项目的独立临时副本运行。

## 从作品入口能实际做什么

| 项目说明 | 可打开的演示 | 本次实跑结果 | 立项依据 |
|---|---|---|---|
| [P01 Loadmix Odds · 负载构成与故障比](../../../../loadmix-odds--2a9598--p01/README.md) | [evidence/overview.png](../../../../loadmix-odds--2a9598--p01/evidence/overview.png) | 读取 reversal.json，输出两组构成、效应与判向分布。 | [3 个来源](../briefs/P01.md) |
| [P02 轴向条纹 · Axis Stripe](../../../../axis-stripe--2a9598--p02/README.md) | [evidence/spectrum-and-stripes.png](../../../../axis-stripe--2a9598--p02/evidence/spectrum-and-stripes.png) | probe 输出 point、line-x、line-y 三种增益和代价。 | [3 个来源](../briefs/P02.md) |
| [P03 抽签之前 · Before the Draw](../../../../before-the-draw--2a9598--p03/README.md) | [evidence/demo.txt](../../../../before-the-draw--2a9598--p03/evidence/demo.txt) | 默认四人志愿案例打印精确份额、改善环与耗尽次序。 | [4 个来源](../briefs/P03.md) |
| [P04 相位折返线 · Fringe Ledger](../../../../fringe-ledger--2a9598--p04/README.md) | [index.html](../../../../fringe-ledger--2a9598--p04/index.html) | 触屏点选像素，四个方向微调后回到 (28,20)。 | [3 个来源](../briefs/P04.md) |
| [P05 Kin Parcel · 家谱分送本](../../../../kin-parcel--2a9598--p05/README.md) | [evidence/v3-sample/share/tree.ged](../../../../kin-parcel--2a9598--p05/evidence/v3-sample/share/tree.ged) | 预览、导出、重开、核验分享树，分享件列出三位亲属。 | [3 个来源](../briefs/P05.md) |
| [P06 Fluent Ripples · 翻译变更回声](../../../../fluent-ripples--2a9598--p06/README.md) | [evidence/firefox-paths.txt](../../../../fluent-ripples--2a9598--p06/evidence/firefox-paths.txt) | Firefox 快照输出实际改动字段及可追溯引用链。 | [4 个来源](../briefs/P06.md) |
| [P07 Envelope Spool · 信封卷宗](../../../../envelope-spool--2a9598--p07/README.md) | [evidence/reading-room/manifest.json](../../../../envelope-spool--2a9598--p07/evidence/reading-room/manifest.json) | split → inspect → verify → pack，三封共 676 字节，重装摘要与原卷一致。 | [3 个来源](../briefs/P07.md) |
| [P08 扇品尺 · Fan Datum](../../../../fan-datum--2a9598--p08/README.md) | [demo/six-string/a4-tiles.pdf](../../../../fan-datum--2a9598--p08/demo/six-string/a4-tiles.pdf) | 默认输出三张 A4 拼页、150 个量测交点。 | [3 个来源](../briefs/P08.md) |
| [P09 Loop Head · 闭环水头](../../../../loop-head--2a9598--p09/README.md) | [evidence/comparison.txt](../../../../loop-head--2a9598--p09/evidence/comparison.txt) | fork.json 解出一连通分量，最大质量与水头残差均为 0。 | [3 个来源](../briefs/P09.md) |
| [P10 Cue Ancestry · 字幕时间谱](../../../../cue-ancestry--2a9598--p10/README.md) | [evidence/studio/index.html](../../../../cue-ancestry--2a9598--p10/evidence/studio/index.html) | 生成 studio HTML/VTT 后，用浏览器追溯前驱与上界并下载。 | [4 个来源](../briefs/P10.md) |
| [P11 Divide Once · 分物之后](../../../../divide-once--2a9598--p11/README.md) | [evidence/decision-demo.txt](../../../../divide-once--2a9598--p11/evidence/decision-demo.txt) | NYU 算例拆分 B，双方得到的份额合计三件。 | [3 个来源](../briefs/P11.md) |
| [P12 Induction Line · 试牌者](../../../../induction-line--2a9598--p12/README.md) | [index.html](../../../../induction-line--2a9598--p12/index.html) | 不同种子在两次试牌后胜出，错误提交两次进入败局。 | [3 个来源](../briefs/P12.md) |
| [P13 Crossing Stakes · 交点押步](../../../../crossing-stakes--2a9598--p13/README.md) | [index.html](../../../../crossing-stakes--2a9598--p13/index.html) | 交点设锚改变两轨落点，两组实局产生胜局和败局。 | [3 个来源](../briefs/P13.md) |
| [P14 Tempo Undertow · 永动的潮拍](../../../../tempo-undertow--2a9598--p14/README.md) | [media/undertow.opus](../../../../tempo-undertow--2a9598--p14/media/undertow.opus) | 默认渲染后生成主音频与 compare.opus；仓库主试听为双声道 Opus，封装时长 112.0065 秒。 | [3 个来源](../briefs/P14.md) |
| [P15 Fold Allowance · 书芯进退尺](../../../../fold-allowance--2a9598--p15/README.md) | [example/output/proof.pdf](../../../../fold-allowance--2a9598--p15/example/output/proof.pdf) | 示例输出四张纸的八个印面、印刷与校样 PDF 及两份 CSV。 | [3 个来源](../briefs/P15.md) |
| [P16 Contraction Ledger · 张量收缩账本](../../../../contraction-ledger--2a9598--p16/README.md) | [evidence/budget-optimal.txt](../../../../contraction-ledger--2a9598--p16/evidence/budget-optimal.txt) | 预算例优化核对 320 个全局指派，执行路径逐元素完全相等。 | [3 个来源](../briefs/P16.md) |

项目 README 提供启动方法。默认命令会生成文件的项目在临时副本创建新目录；P10 的演示输出改用本次独立目录。P04、P12、P13 在本机网页服务运行。两份纸样入口分别由 PDF 解析器识别为三页与八页，P14 入口由 ffprobe 识别为双声道 Opus。

## 浏览器操作证据

- **P04**　390×844 和 320×640 原位触控四次，快读区域及坐标按预期更新，归档另有桌面图。[原始操作记录](../../../../fringe-ledger--2a9598--p04/evidence/reproduction.txt) · [归档画面](../../../../fringe-ledger--2a9598--p04/evidence/touch-320.png)
- **P10**　1280×900 与 375×812 用 Enter 选 C0004，追到前驱的 C0003、返回并查父界，下载字节与 VTT 相同。[原始操作记录](../../../../cue-ancestry--2a9598--p10/evidence/v3-ui.txt) · [归档画面](../../../../cue-ancestry--2a9598--p10/evidence/v3-views/mobile.png)
- **P12**　1360×850 和 375×812 分别从可见信息为两组种子挑试牌，验证前驱更新、胜局与重复错误提交的败局。[原始操作记录](../../../../induction-line--2a9598--p12/evidence/v3-browser.txt) · [归档画面](../../../../induction-line--2a9598--p12/evidence/v3-mobile-comparison.png)
- **P13**　1366×920 和 390×844 从同一交点选择两种锚，落点分别为 (0,2) 和 (2,3)，实玩后可回看胜败两份局谱。[原始操作记录](../../../../crossing-stakes--2a9598--p13/evidence/v3/desktop.json) · [归档画面](../../../../crossing-stakes--2a9598--p13/evidence/v3/mobile-cascade.png)

本次在 Chromium 重跑四个项目提供的 V3 或最新触控脚本，四次退出均为 0。归档中元数据列出的 17 张浏览器 PNG 均能解码。P13 另有与桌面记录对应的 [触控实局 JSON](../../../../crossing-stakes--2a9598--p13/evidence/v3/mobile.json)。

## 需求证据与核验范围

每份立项记录均列出 3–4 项来源。P03、P05、P07、P13 由 README 链接到项目内的来源说明，其余 README 可直接定位三条或更多外部引用。九个工作流程型候选 P05–P11、P15、P16 在[现实需求记录](../demand-research.md)中列出对象、文档或问题、具体改善目标。P03 附公开实习抽签实践。P01、P02、P04 是方法实验，P12、P13 和 P14 分别以玩法和听觉表达作为验收目标。

核验覆盖交付入口、代表性运行与上述浏览器脚本。引文检查覆盖来源的可定位性；本次没有重访所有站点、重复全部科学实验、进行人耳听评、打印纸样或使用实体手机。项目版本的独立验收见各项目的独评记录。

## 文档差异记录

初查时 P07、P12、P13 的 README 有启动方法，元数据尚未设 run 字段。P08 立项简述将“扇品指板模板”误写为“布品模板”。两项均已反馈批次负责人。在本次实际运行覆盖的入口中，未发现失败的启动命令或缺失演示。
