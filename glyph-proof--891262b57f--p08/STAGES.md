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
