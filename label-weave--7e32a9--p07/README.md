# Label Weave · 标签织层

将 Audacity 导出的标签移交给 Praat。时间尺上可看出重叠的区间和落在同一时刻的标记，再逐条检查、移动或重命名目标层。导出 TextGrid、逐行审计 CSV 或可重新打开的工程。

![在 Chromium 导入例子后的时间尺、分层与标签表](evidence/desktop.png)

## 使用

1. 在此目录运行 `python3 -m http.server 8765 --bind 127.0.0.1`，打开 `http://127.0.0.1:8765/`。页面和转换均可离线运行。
2. 在 Audacity 中导出标签文本，选择 **Open labels or project**，或用 **Load example** 试试本项目自编的编辑台样例。
3. 选择时间尺上的标记或源标签，检查时间、来源行和频率范围。**Focus selected label** 缩小到选中标签附近，**Pan time view** 沿整条时间线移动，**Show full range** 恢复全览。这些操作只调整显示范围。将它移到现存层或新层，按需修改目标层名。冲突必须先解决才能应用这次移动。
4. 按需调整 **Grid end**，导出 **TextGrid**。若要交接或日后复核，同时导出 **Audit CSV** 和 **Save project**。再次打开 JSON 工程可恢复层名、分配和时长。

## 转换规则

- 源格式为 UTF-8 标准 Audacity TSV 和频谱标签扩展。每条标签保留稳定 ID、原始 TXT 行号、完整文字和源时间。秒数以 JavaScript 双精度表示。
- 结束时间大于开始时间的记录进入间隔层。前一区间恰好在后一区间开始时结束，则可以放在同层。按开始时间从早到晚重用首个空闲层，只有现有层全忙时创建新层。
- 起止时间相等进入点层。同一时点只能在同一层出现一次，重合的点自动分层。自动分配可逐条改动。
- 所有层覆盖相同的时间域。从 0 秒开始，默认以最后一个标签结束为界。仅含位于 0 秒的点时默认到 1 秒。区间层填充无标记间隙，以满足 Praat 的相接区间约束。引号按 Praat 文本规则转义。
- 频率上下界在 CSV 和工程中保留。TextGrid 无频率字段。添加的空隙和用户原有的空标签可通过工程中的 ID 区分。CSV 对潜在公式文本添加单引号。JSON 保留逐字原文。
- 标签文件不超过 5 MiB，工程 JSON 不超过 40 MiB，每份工程最多 5,000 条标签。工程允许更大文件，以容纳 JSON 转义和附加字段。若 Audacity 导出时省略了原标签轨身份，这份格式本身无法恢复该信息。输入格式不含媒体文件，TextGrid 时间域末端需使用者核对。工程通过明确保存后的 JSON 恢复。

## 需求与参照

Audacity 公开文档说明其标签数据可作为文本在不同工程或应用之间交换。将区间重叠、有同一时点的标记与可选频率数据转入 Praat 时，需要明确层归属和保留可稽查的源信息。实际查阅了三份文档。

- Audacity 的导入导出页说明三列 TSV 及反斜线开头的追加频率行。这规定本工具所接受的两种 Audacity 文本形式。 [Audacity 文档](https://manual.audacityteam.org/man/importing_and_exporting_labels.html)
- Praat 文件格式示例给出 IntervalTier、TextTier、双引号转义及层内时间约束。这规定输出和外部读回的验证标准。 [Praat 文档](https://www.fon.hum.uva.nl/praat/manual/TextGrid_file_formats.html)
- Sonic Visualiser 手册公开了分隔文本的导入和 annotation layer 的导出工作流。本工具采用可读的源标签表和明确的目标层，以便进行专门的 Audacity → Praat 转移。 [Sonic Visualiser 手册](https://www.sonicvisualiser.org/doc/reference/4.5.2/en/)

以上是格式与工作流证据。项目暂无独立用户访谈。界面发散和选择记录见 [计划](PLAN.md)，使用了 [Codex Designer 原生分支](https://github.com/juglanshutao-sudo/codex-designer/tree/feat/codex-wish-native) 的设计方法和 Playwright。程序无外部运行依赖、字体下载或网络请求。示例和界面由本项目编写。

## 验证

- V0 的 `node --test model.test.cjs` 检查重叠、同点、输入诊断、层数、频率及重开等。红绿结果见 [evidence](evidence/)。
- V1 的 `python3 browser_test.py` 需要 Python Playwright 和 `/usr/bin/chromium`，会启动回环 HTTP 服务。桌面和小屏都测试导入、拒绝冲突、重新分层、重命名、时长设置、导出、字节一致重开和坏输入恢复。见 [浏览器日志](evidence/browser.txt)、[小屏](evidence/mobile.png) 和 [编辑后桌面](evidence/edited.png)。
- 可单独安装 `praat-parselmouth==0.4.7` 后运行 `python3 refcheck.py`，用内置 Praat 6.1.38 读取浏览器实际下载的 [TextGrid](evidence/example.TextGrid)。核对时长和层数、含双引号的层名、前置空区间、普通文字及同秒的两个点。见 [独立解析器输出](evidence/praat.txt) 和 [同一工程的导出审计](evidence/example-audit.csv)。

对冻结版本 `acaf868` 的独立盲审与功能评审由 `/root/review_p07` 执行。评审复现了接近 5 MiB 的 TSV 可导出大于 5 MiB 的工程却无法重开，也指出表格滚动提示、层名称及小屏详情位置三个交互问题。V2 分开限制并在保存前检查确切 JSON 字节数，表格显示可辨识的层名、滚动提示，小屏把详情放在时间尺下。浏览器回归从 4,985,766 字节 TSV 保存出 5,467,026 字节工程后重新打开。V3 可缩小时间窗口并沿时间轴平移，适合核对全局视图中很短的标记。新增回归同时检查缩放和平移的可见性、恢复和导出。V2/V3 的最终版本待独立复验。
