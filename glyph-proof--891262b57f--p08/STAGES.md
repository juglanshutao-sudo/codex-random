# 阶段记录

## V0 · 验证会误报的比较方法

风险是子集重编号会让逐 GID 比较永远失败。约定相同 fi 轮廓与 460 单位前移应通过，删去 liga 应恢复两个独立字形。在 FontBuilder 原创微字库上用 fontTools 真正裁剪，以 HarfBuzz 10.2.0 独立塑形。原版 GID 10，子集 GID 9，两边轮廓摘要相同。删去 liga 后是两个簇，前移 350+215。执行 `python pilot.py` 可重复。原始值见 evidence/v0.json。

## V1 · 从发布语料生成判定

实现 TSV → HarfBuzz → 公共区间对齐 → em 轮廓/字位 → JSON 与离线成对图版。加入带开关的连字、组合符锚点、阿拉伯连接形态、空格、复合字形、重编号与 WOFF 封装。18 次 CLI 调用覆盖六个条件，每个三次，结果与事前预期一致。算法测试运行 8 项。主入口、原始记录链接和命令见 README。

## 图版选择与检查

已读 codex-designer 的 feat/codex-wish-native 分支 SKILL 和 design-methodology。比较四种布局：整页叠印容易混淆来源；差异列表适合检索但缺少字形参照；左右滚动的长卷适合长句但在手机上难以同时比较；最终使用左右同尺度、逐行独立的校样纸，每行保留参数与可展开的逻辑区间。深灰墨色呈现通过样文，锈红配文字呈现差异。首屏提供筛选；窄屏保留两列以便并视。

使用 Chromium 与 Playwright 打开实际生成的 HTML。以键盘切换差异筛选，5 行变 1 行；展开差异可读到 [0,2)；恢复全部回到 5 行。1200×820 与 375×780 实测无横向溢出。实际打开两张截图目检，文字、字形、焦点边框均可辨。复验命令如下，需系统 chromium 和 Python 包 playwright。

```sh
python browser_check.py evidence/lost-liga/proof.html /tmp/proof-screens
```

[桌面截图](evidence/screens/desktop.png) · [窄屏截图](evidence/screens/narrow.png) · [浏览器行为原始记录](evidence/screens/result.json)

## 待复访

V1 供独立评审。后续可针对具有真实复杂表的大字库验证结果，并让发布人员能从锚点报告读出偏移量与受影响的具体 glyph。客户现场、跨引擎、混排页与不同光栅器的覆盖目前没有实测。

## V2 · 截断输入的退出状态

独立审查在 V1 提交 `7a392e184db5d024fac668ad84e8b4296b7b9ada` 上识别出 CLI 合同缺口。发版复制若只传到第 50、300 或 700 字节，解析库解码表目录或读表时抛出异常，旧程序退出 1 且没有报告。7 字节样本此前已正确退出 2。针对 TTF 与 WOFF 各四个长度建立回归用例，在修复前执行，新用例复现 6 个失败。

修订 audit.py 的字体容器入口。解析 SFNT 前逐项核对表目录、偏移与长度；WOFF/WOFF2 核对头及声明总字节数，发现截断时指出字体、所缺的表或所需长度。避免捕获整个程序的断言，也不将内部计算错误换成输入诊断。修复后 8 种截断均退出 2、无堆栈与产物。9 项单元测试通过，原有两种内容判定仍由公共 CLI 对照验证。[8 次实际失败分类](evidence/v2/truncation.json) · [单元测试](evidence/v2/tests.txt)

## V3 · 在真实发布字库中定位差异幅度

审查截图发现 HTML 只能读出“前移变化”，无法看到变化量。report.py 现在从对应逻辑区间两侧的塑形记录提取数据：显示区间总前移和有对应位置的输出字形 x/y 偏移，均给出原值、交付值和差。连字拆开导致字形数不同，报告只给区间前移，不为某个字形虚构一对一对应。数值显示到五位小数，精确 em 分数保留于鼠标提示和 JSON。增加了两项指标回归用例。

另以 6,253 字形的正式 DejaVu Sans 2.37 及 8 条可编辑样文建立五种文字的发布演练。release_study.py 构造四种布局配置的 WOFF 交付包，逐一从公共 CLI 塑形，输出各自的原始报告和字库供复查。保留功能全通过；删连字、删 mark/mkmk、合并删除分别阻断 1、3、4 行。两个首次独立生成的 summary.json 一致；正式 UI 再运行实测为 8→4→8，桌面及手机均可展开数值，无水平溢出。实际打开两张截图查验，窄屏将差量换到下一行，左右校样仍同尺度。V1 证据保留原件。[正式图版](evidence/v3/proof.html) · [原始输出](evidence/v3/report.json) · [桌面截图](evidence/v3/screens/desktop.png) · [窄屏截图](evidence/v3/screens/narrow.png) · [行为记录](evidence/v3/screens/result.json)

实际复验入口如下。前两项无需浏览器，第三项需 Chromium 及 Playwright。运行代码已携带原字体许可和压缩包。

```sh
python -B -m unittest -v
python -B release_study.py ./new-release-run
python -B browser_check.py evidence/v3/proof.html /tmp/release-screens
```

剩余边界为客户现场、垂直排版、段落 bidi、可变字体与光栅结果；本次证据对应单一字体版本、引擎及给定样文。独立 V1 审查者与实现者身份见 reviews/，V2/V3 的此处记录属于作者复测。
