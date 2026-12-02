# 批次 20261201-7e91ac

工作分支为 lab/20261201-7e91ac。项目采用独立目录，表中的运行说明、演示和评审均随源码保存。各项目元数据记录受审版本。[批次受验源码](https://github.com/juglanshutao-sudo/codex-random/commit/cb5dac1bfb55587e7edbf1a3b5d656140218f3f5) · [终验工作树](https://github.com/juglanshutao-sudo/codex-random/commit/463f721e809b9299dd6b4b798f60e8a31c5a28fa)。共同登记中各槽位的 code_version 指向合入 main 的交付提交。

[共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-7e91ac) · [选题与环境](discovery.md) · [全库分类索引](https://github.com/juglanshutao-sudo/codex-random/blob/main/_lab/catalog/README.md)

| 槽位 | 作品与运行说明 | 类别 | 体验与机制 | 完成状态 | 演示或原始结果 | 独立评审 |
|---|---|---|---|---|---|---|
| P01 | [Cycle Lens · 等待时间的置信区间有多准？](../../../cycle-lens--7e91ac--p01/README.md) | 工程科研 | 在完整再生周期上计算比率残差置信区间并与独立顾客区间成对比较 | V3 研发验收通过 | [实测](../../../cycle-lens--7e91ac--p01/coverage.png) | [3 人](../../../cycle-lens--7e91ac--p01/reviews/README.md) |
| P02 | [Volume Ledger · 换网格时，质量去了哪里？](../../../volume-ledger--7e91ac--p02/README.md) | 工程科研 | 精确交叠投影与中心插值的质量缺陷对偶证书 | V3 研发验收通过 | [实测](../../../volume-ledger--7e91ac--p02/evidence/cycles.png) | [3 人](../../../volume-ledger--7e91ac--p02/reviews/README.md) |
| P03 | [Session Seams｜从停顿推断会话边界](../../../session-seams--7e91ac--p03/README.md) | 工程科研 | 控制任务内等待与任务间隔分布，在同一事件流比较空闲超时和定长窗口的过分切割与合并 | V3 研发验收通过 | [实测](../../../session-seams--7e91ac--p03/evidence/phase-summary.csv) | [3 人](../../../session-seams--7e91ac--p03/reviews/README.md) |
| P04 | [Rare Count · 哪种近似会改变一批零件的超限判断？](../../../rare-count--7e91ac--p04/README.md) | 工程科研 | 用 Poisson-binomial 递推与小规模枚举测量同均值异质概率下 Poisson 近似和正态连续性修正的阈值误差 | V3 研发验收通过 | [实测](../../../rare-count--7e91ac--p04/evidence/tail-risk.png) | [3 人](../../../rare-count--7e91ac--p04/reviews/README.md) |
| P05 | [底片对号 · Plate Key](../../../plate-key--7e91ac--p05/README.md) | 实用软件 | 针对逐卷接触表的显式帧号和档名抽取规则，区分半格 A 后缀、重扫版本、重复占位和漏扫，输出逐帧对照清单 | V3 研发验收通过 | [实测](../../../plate-key--7e91ac--p05/evidence/handoff.csv) | [1 人](../../../plate-key--7e91ac--p05/reviews/README.md) |
| P06 | [Format Triage · 格式验证分诊台](../../../format-triage--7e91ac--p06/README.md) | 实用软件 | 解析 XML 验证状态及消息层级，按一致签名归并并可追溯原文件 | V3 研发验收通过 | [实测](../../../format-triage--7e91ac--p06/evidence/demo/review-queue.csv) | [1 人](../../../format-triage--7e91ac--p06/reviews/README.md) |
| P07 | [Gradient Card · 扩散梯度采集核对卡](../../../gradient-card--7e91ac--p07/README.md) | 实用软件 | 联合核对 b 值、三行 b 向量长度、逐卷范数和阈值分壳并保留卷号 | V3 研发验收通过 | [实测](../../../gradient-card--7e91ac--p07/evidence/protocol-mismatch.txt) | [1 人](../../../gradient-card--7e91ac--p07/reviews/README.md) |
| P08 | [Hydrometer Book｜发酵比重记录簿](../../../hydrometer-book--7e91ac--p08/README.md) | 实用软件 | 以校准系数及初始、当前折射糖度计算发酵后校正比重，传播仪器测量区间并比对可选实测密度 | V3 研发验收通过 | [实测](../../../hydrometer-book--7e91ac--p08/evidence/curves.png) | [1 人](../../../hydrometer-book--7e91ac--p08/reviews/README.md) |
| P09 | [盐议会 · Salt Parliament](../../../salt-parliament--7e91ac--p09/README.md) | 游戏 | 跨回合在提税、储备、配给与派系承诺间配置资源，含结局与可验证行动回放 | V3 研发验收通过 | [实测](../../../salt-parliament--7e91ac--p09/evidence/desktop-pledge.png) | [1 人](../../../salt-parliament--7e91ac--p09/reviews/README.md) |
| P10 | [河口守望 · The Estuary](../../../mirror-chamber--7e91ac--p10/README.md) | 视觉艺术 | 追踪射线在三角镜室的逐次反射直至命中有色物体，生成反射阶数分层印样 | V3 研发验收通过 | [实测](../../../mirror-chamber--7e91ac--p10/evidence/estuary/edition.png) | [1 人](../../../mirror-chamber--7e91ac--p10/reviews/README.md) |
| P11 | [Boolean Cofactor · 给等值比较器排变量](../../../boolean-cofactor--7e91ac--p11/README.md) | 基础系统 | 以 Shannon 分解和唯一表构建有序简约决策图，产生异或反例和逐层宽度，支持指定顺序及小规模最优序枚举 | V3 研发验收通过 | [实测](../../../boolean-cofactor--7e91ac--p11/evidence/fixed.json) | [1 人](../../../boolean-cofactor--7e91ac--p11/reviews/README.md) |
| P12 | [Harp Passage · 竖琴排练踏板谱](../../../harp-passage--7e91ac--p12/README.md) | 创作工具 | 按七组踏板位置与等音拼写搜索和弦可演奏状态，优化相邻变换并输出踏板图 | V3 研发验收通过 | [实测](../../../harp-passage--7e91ac--p12/evidence/quay.txt) | [1 人](../../../harp-passage--7e91ac--p12/reviews/README.md) |
| P13 | [第三轮 · Pursuit Line](../../../pursuit-line--7e91ac--p13/README.md) | 游戏 | 在轮换领骑、尾流节能、有限队员体能与第三位完赛计时的约束下安排配速 | V3 研发验收通过 | [实测](../../../pursuit-line--7e91ac--p13/evidence/branch-finish.png) | [1 人](../../../pursuit-line--7e91ac--p13/reviews/README.md) |
| P14 | [Tile Quotient · 环面彩砖对称分类器](../../../tile-quotient--7e91ac--p14/README.md) | 基础系统 | 枚举二面体与环面平移作用求稳定子、轨道代表和等价映射证书 | V3 研发验收通过 | [实测](../../../tile-quotient--7e91ac--p14/evidence/count-3x3.json) | [1 人](../../../tile-quotient--7e91ac--p14/reviews/README.md) |
| P15 | [果园花边字典 · Orchard rules](../../../folio-rhythm--7e91ac--p15/README.md) | 创作工具 | 用平面 frieze 群变换展开手写母题，裁取矢量重复单元并输出排列样张 | V3 研发验收通过 | [实测](../../../folio-rhythm--7e91ac--p15/evidence/orchard/orchard.pdf) | [1 人](../../../folio-rhythm--7e91ac--p15/reviews/README.md) |
| P16 | [练指笺 · Piano Fingers](../../../piano-fingers--7e91ac--p16/README.md) | AI 工作流 | 从标注音阶和短句学得条件转移分数，以动态规划选指并允许钉住已知手指重新解码 | V3 研发验收通过 | [实测](../../../piano-fingers--7e91ac--p16/evidence/held-out.json) | [1 人](../../../piano-fingers--7e91ac--p16/reviews/README.md) |

具备项目验收记录的槽位 16/16，探索 4 项，有需求依据 4 项。
在 Linux 工作区中，主智能体与子智能体合计最多同时占用 7 个槽位。16 个项目各有一名负责人，P16 另有一名语料协作者。四项研究各有三名独立评审，其余每项各有一名。每项的负责人、评审者、冻结版本和复验结论见对应目录。

## 从哪里开始

- 玩一局《盐议会》，试试少征一次盐税后是否还能履行下一季的配给承诺。手机与桌面均可操作。
- 打开 The Estuary 的三张印样和逐像素反射阶数图，比较同一只鹭如何沿不同光路重复出现。
- 在 Cycle Lens 重放 7,200 条轨迹，查阅再生法在主条件下取得优势却未达到名义覆盖率的原因。

研究结论限于各自的固定模型与样本。比重示例是模拟测量；指法标签由项目编写，未由钢琴教师验证。实物竖琴、场地自行车运动员及镜室装置未参与测试。两个网页游戏在本地 Chromium 实际运行。

## 下载、运行与复验

只取本批时，可从默认分支稀疏检出 16 个项目及其汇总目录。

```sh
git clone --filter=blob:none --sparse https://github.com/juglanshutao-sudo/codex-random.git lab-7e91ac
cd lab-7e91ac
git sparse-checkout set --no-cone '/*--7e91ac--p*/' '/_lab/batches/20261201-7e91ac/'
```

两款游戏由本地静态服务器提供。在《盐议会》的项目目录执行 `python3 -m http.server 8000 --bind 127.0.0.1`，浏览器打开 `http://127.0.0.1:8000`。《第三轮》使用同一命令，将端口改为 8013。源码与画面素材均随项目交付。

在本报告所在目录执行 `python3 verify.py` 可重跑 16 套项目测试。完整终验使用 `python3 verify.py --browser --reproduce`，包含 Chromium 桌面与手机实玩、四项研究的数据重演、21 组印样检查和指法模型重训。Linux 环境使用 Python 3、Node.js、mpmath、NumPy、Pillow、Playwright、Chromium 和 Inkscape。个别项目的可选制图、制版依赖见其运行说明。本次 16 套合计 145 项测试全部通过。《盐议会》在两种视口、《第三轮》在三种视口完成浏览器复验，页面脚本错误均为零。[批次终验输出](verification.txt)

重建或核对本报告：在本目录运行 `python3 report.py` 或 `python3 report.py --check`。
