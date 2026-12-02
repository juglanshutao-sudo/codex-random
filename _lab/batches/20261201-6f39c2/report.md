# 自主研发实验室 · 20261201-6f39c2

16 个项目已完成核心实现、独立评审修正和 V3 复验。P01–P04 是四项可复现实验，P05–P08 是计入需求配额的四项实践软件。其余项目各自的价值依据、需求来源与实验边界见项目说明。

## 从哪里开始

- 想直接试玩，可从[四畦果园的启动说明](../../../orchard-commons--6f39c2--p09/README.md)进入，亲自试一次局部合理、全盘无解的划分。
- 想做一件作品，可从[千花玻璃兽谱的工作室说明](../../../cane-bestiary--6f39c2--p10/README.md)进入，从截面反查配方，再尝试换色与排布。
- 想看结论怎样改变，可对照[沙堆实验](../../../toppling-clocks--6f39c2--p02/README.md)的轨迹采样与独立平衡样本，两种实验对同一门槛给出了不同结果。

| 四畦果园 · 实机截图 | 千花玻璃兽谱 · 导出作品 | 中轴诗 · 实机截图 |
|---|---|---|
| ![果园谜题](../../../orchard-commons--6f39c2--p09/evidence/desktop.png) | ![千花玻璃飞蛾](../../../cane-bestiary--6f39c2--p10/works/moth.png) | ![中轴诗编辑器](../../../spine-poem--6f39c2--p12/evidence/desktop.png) |

## 项目与证据

| 槽位 | 项目与使用说明 | 类别 | 完成状态 | 实测机制或结论 | 演示与报告 |
|---|---|---|---|---|---|
|P01|[连续批次的继电器合检](../../../relay-pool-trials--6f39c2--p01/README.md)|F · 运筹与概率研究|V3 复验通过|6/6 个高相关条件节省 10.87%–34.97%；增加独立历史参数估计与有限批次近并列的精确规划。|[演示](../../../relay-pool-trials--6f39c2--p01/evidence/calibration.csv) · [审查](../../../relay-pool-trials--6f39c2--p01/reviews/README.md)|
|P02|[沙堆雪崩的两把尺](../../../toppling-clocks--6f39c2--p02/README.md)|F · 离散动力系统研究|V3 复验通过|登记的 3 个尺寸中 2 个达到 2% 门槛，独立平衡抽样中为 1 个；生成树与再生盘的双射经独立穷举复验。|[演示](../../../toppling-clocks--6f39c2--p02/evidence/reversal.png) · [审查](../../../toppling-clocks--6f39c2--p02/reviews/README.md)|
|P03|[等和骰子的补集对偶与循环谱](../../../pip-cycle-atlas--6f39c2--p03/README.md)|F · 组合概率研究|V3 复验通过|377 个可行预算验证对偶，48,187 对边权全部一致；均匀多重库存仍保持优势，不均匀库存有显式反例。|[演示](../../../pip-cycle-atlas--6f39c2--p03/evidence/stock-irregular.json) · [审查](../../../pip-cycle-atlas--6f39c2--p03/reviews/README.md)|
|P04|[异质计数的尾部抽样](../../../tail-tilt-bench--6f39c2--p04/README.md)|F · 随机模拟研究|V3 复验通过|九个稀有条件通过原门槛，理论界解释这一保证；第五种倾斜对三个均值门槛条件再降标准误差 18.11%–20.20%。|[演示](../../../tail-tilt-bench--6f39c2--p04/evidence/optimal.txt) · [审查](../../../tail-tilt-bench--6f39c2--p04/reviews/README.md)|
|P05|[Score Cues 排练号索引](../../../score-cues--6f39c2--p05/README.md)|C · 乐团排练筹备|V3 复验通过|真实 22 声部总谱通过回放；空小节、弱起与混合拍号可给出精确等待拍数。|[演示](../../../score-cues--6f39c2--p05/evidence/duo-timing.csv) · [审查](../../../score-cues--6f39c2--p05/reviews/README.md)|
|P06|[ForkLeg 定向赛分段复盘](../../../forkleg--6f39c2--p06/README.md)|C · 体育赛事计时|V3 复验通过|4 份 IOF 官方样本回放；750 行额外测试中，排除选手自己的中位数对照未漏报基线遗漏的 24 项。|[演示](../../../forkleg--6f39c2--p06/examples/coach-101.txt) · [审查](../../../forkleg--6f39c2--p06/reviews/README.md)|
|P07|[Ancestor Slots 家谱重复祖先审阅](../../../ancestor-slots--6f39c2--p07/README.md)|C · 家谱档案整理|V3 复验通过|按代统计重复祖先，并可按序号追踪任意见证路径；验证含 80 代、2 的 79 次方条路径的案例。|[演示](../../../ancestor-slots--6f39c2--p07/evidence/river.txt) · [审查](../../../ancestor-slots--6f39c2--p07/reviews/README.md)|
|P08|[EPW Gaps 建筑气象缺测定位](../../../epw-gaps--6f39c2--p08/README.md)|C · 建筑能耗模拟输入|V3 复验通过|在凤凰城 8,760 个气象时段中回查字段与行号；三轮受控注入各定位全部 32 个异常字段小时。|[演示](../../../epw-gaps--6f39c2--p08/examples/audit.txt) · [审查](../../../epw-gaps--6f39c2--p08/reviews/README.md)|
|P09|[四畦果园](../../../orchard-commons--6f39c2--p09/README.md)|B · 图形逻辑游戏|V3 复验通过|四张唯一解关卡经桌面与触屏模拟通关；可指出局部合法却使全盘无解的划分。|[演示](../../../orchard-commons--6f39c2--p09/index.html) · [审查](../../../orchard-commons--6f39c2--p09/reviews/README.md)|
|P10|[千花玻璃兽谱](../../../cane-bestiary--6f39c2--p10/README.md)|D · 生成艺术版画|V3 复验通过|创作嵌套千花玻璃截面；SVG 与逆向采样互校，并能从成品回查配方。|[演示](../../../cane-bestiary--6f39c2--p10/index.html) · [审查](../../../cane-bestiary--6f39c2--p10/reviews/README.md)|
|P11|[沉默电台双人案](../../../dead-air-duet--6f39c2--p11/README.md)|B · 纸本合作推理|V3 复验通过|两个独立案卷、12 份 A4 印件。纸面选问提示在两案的模型通关率分别为 34.03% 和 79.86%。|[演示](../../../dead-air-duet--6f39c2--p11/print/last-ferry/00-rules.pdf) · [审查](../../../dead-air-duet--6f39c2--p11/reviews/README.md)|
|P12|[字脊诗摺](../../../spine-poem--6f39c2--p12/README.md)|D · 约束文学创作|V3 复验通过|从原文选词生成中轴诗，验证 50% 与 100% 规则；可指定同字的另一次出现，并追溯或导出整首诗。|[演示](../../../spine-poem--6f39c2--p12/index.html) · [审查](../../../spine-poem--6f39c2--p12/reviews/README.md)|
|P13|[PatchKiln 缺损照片的图像块字典](../../../patch-kiln--6f39c2--p13/README.md)|E · 离线无监督学习与图像恢复|V3 复验通过|单张留出照片的四方孔条件中，三种种子平均为字典 15.88 dB、自适应混合与调和插值均为 16.91 dB；附固定字典消融与局部图像。|[演示](../../../patch-kiln--6f39c2--p13/evidence/block-detail.png) · [审查](../../../patch-kiln--6f39c2--p13/reviews/README.md)|
|P14|[Palette Pact 配色约束求解器](../../../palette-pact--6f39c2--p14/README.md)|C · 颜色计算与约束优化|V3 复验通过|解释有限候选色的最优修复或冲突。12 个标签共享锁色背景的案例中，最优配色相同，搜索从 8192 减至 26 个节点。|[演示](../../../palette-pact--6f39c2--p14/examples/counter.result.json) · [审查](../../../palette-pact--6f39c2--p14/reviews/README.md)|
|P15|[LoopLedger 针织线圈生命周期追踪器](../../../loopledger--6f39c2--p15/README.md)|G · 纺织机器指令解释|V3 复验通过|从线圈回查针床、祖先和源码行。独立评审将 84 个源码前缀与线圈 ID 查询逐一对照完整账本。|[演示](../../../loopledger--6f39c2--p15/examples/f0-line11.json) · [审查](../../../loopledger--6f39c2--p15/reviews/README.md)|
|P16|[RoomRotor 稳定搭档配对与反证](../../../roomrotor--6f39c2--p16/README.md)|G · 组合算法与匹配|V3 复验通过|为同侧严格偏好生成稳定配对或无解证书；无解样例中的 105 种配对各有可复查的阻挡对。|[演示](../../../roomrotor--6f39c2--p16/evidence/two-rotations.certificate.json) · [审查](../../../roomrotor--6f39c2--p16/reviews/README.md)|

## 版本与责任

实际并发上限为 7 个位置，包含主任务。16 名独立项目负责人按槽位分波执行。探索项目每项由三名独立评审分别负责已有工作与假设、方法与实现、复现与反例。普通项目逐项由另一任务实际使用和检查。主任务另参与了 P01、P02、P03、P05、P09 的修正或深化，最终复验均由独立任务承担。

|槽位与负责人|V1 评审对象|独立 V1 审查任务|V3 复验对象|最终复验任务|
|---|---|---|---|---|
|P01 · /root/p01|[fd9a3eb07c](https://github.com/juglanshutao-sudo/codex-random/commit/fd9a3eb07c1bb206bc36dfa49479510121f97e63)|research_methods、research_repro、research_sources|[f2c334c421](https://github.com/juglanshutao-sudo/codex-random/commit/f2c334c4212118a3924009174b7e5906b06214c2)|p07|
|P02 · /root/p02|[370e8278ff](https://github.com/juglanshutao-sudo/codex-random/commit/370e8278ff92997f138c33c78c665845073e24c8)|research_methods、research_repro、research_sources|[3889ed46cf](https://github.com/juglanshutao-sudo/codex-random/commit/3889ed46cfcc33b531b650cc5fd482b58b8cf408)|research_repro|
|P03 · /root/p03|[370e8278ff](https://github.com/juglanshutao-sudo/codex-random/commit/370e8278ff92997f138c33c78c665845073e24c8)|research_methods、research_repro、research_sources|[f3e6ec908d](https://github.com/juglanshutao-sudo/codex-random/commit/f3e6ec908dfd86c0bee4d828e5d1956718cff6f0)|p08|
|P04 · /root/p04|[8d10a8a0b8](https://github.com/juglanshutao-sudo/codex-random/commit/8d10a8a0b838ca229c9ebbdae3913dd69cca3ee2)|research_methods、research_repro、research_sources|[ba47b527cc](https://github.com/juglanshutao-sudo/codex-random/commit/ba47b527cc374c46617882b55f6efbf1e97954f5)|p06|
|P05 · /root/p05|[370e8278ff](https://github.com/juglanshutao-sudo/codex-random/commit/370e8278ff92997f138c33c78c665845073e24c8)|research_methods|[084309317d](https://github.com/juglanshutao-sudo/codex-random/commit/084309317d1273cbc2d8a0890b842594f250b515)|p07|
|P06 · /root/p06|[3664957d32](https://github.com/juglanshutao-sudo/codex-random/commit/3664957d3201d3b7c48babe495db02782c53a506)|p07|[1d9bf1e0e9](https://github.com/juglanshutao-sudo/codex-random/commit/1d9bf1e0e930fdf9f1987ddf72030d8d7ddb64ca)|p07|
|P07 · /root/p07|[8216893c6a](https://github.com/juglanshutao-sudo/codex-random/commit/8216893c6a99c13f217831a1b66f97370f8a9873)|p06|[0057d1124e](https://github.com/juglanshutao-sudo/codex-random/commit/0057d1124e6c53e28b6247adf473dc07ffd021ea)|p06|
|P08 · /root/p08|[a5fa36251f](https://github.com/juglanshutao-sudo/codex-random/commit/a5fa36251f9ec52b8e94c4ccaf3a06abef548859)|p10|[8abbfd8e46](https://github.com/juglanshutao-sudo/codex-random/commit/8abbfd8e46892c2993dfef96373ee67c30af9260)|p10|
|P09 · /root/p09|[d539f708c0](https://github.com/juglanshutao-sudo/codex-random/commit/d539f708c0bdce9df6d1c1742ecba4b8ca516a14)|visual_review|[dfdac0c0b1](https://github.com/juglanshutao-sudo/codex-random/commit/dfdac0c0b1609f54e1f17a00daacb9c99bcc8fd9)|p10|
|P10 · /root/p10|[0cdefa037d](https://github.com/juglanshutao-sudo/codex-random/commit/0cdefa037d1e1febbeece8c2153f6066edf15186)|p08|[446c49addf](https://github.com/juglanshutao-sudo/codex-random/commit/446c49addfe04c289e370330cf56c39f695fb97a)|p08|
|P11 · /root/p11|[c461eafb50](https://github.com/juglanshutao-sudo/codex-random/commit/c461eafb503d3195679253f502f23f0b77922600)|p12|[5b1ec9a66d](https://github.com/juglanshutao-sudo/codex-random/commit/5b1ec9a66d44a3c51bcd3b381544c16558345bde)|p12|
|P12 · /root/p12|[8da49ace24](https://github.com/juglanshutao-sudo/codex-random/commit/8da49ace24272a66e1ca4de3fd626f0315b5ea80)|p11|[06190ce353](https://github.com/juglanshutao-sudo/codex-random/commit/06190ce3536c2a43d1fc5620860ae9fb4413357d)|p11|
|P13 · /root/p13|[8d10a8a0b8](https://github.com/juglanshutao-sudo/codex-random/commit/8d10a8a0b838ca229c9ebbdae3913dd69cca3ee2)|research_methods|[1502273eba](https://github.com/juglanshutao-sudo/codex-random/commit/1502273eba388d63bbeec7d27654dd9e278f2c8c)|p08、p11|
|P14 · /root/p14|[ef8ce2eb41](https://github.com/juglanshutao-sudo/codex-random/commit/ef8ce2eb41d6452b9325eb81f7b8b8be44178a8a)|p15|[e08ef5a376](https://github.com/juglanshutao-sudo/codex-random/commit/e08ef5a376af7396f8563270469e3d4265f8b06a)|p15|
|P15 · /root/p15|[335e50c303](https://github.com/juglanshutao-sudo/codex-random/commit/335e50c3039021edec5d4688a704a3181d289c6b)|p14|[78a74c7d60](https://github.com/juglanshutao-sudo/codex-random/commit/78a74c7d609d7d6f589982ef46c4bfb0c9f3986a)|p14|
|P16 · /root/p16|[500d0487aa](https://github.com/juglanshutao-sudo/codex-random/commit/500d0487aa0b85ee4d1c4724e49aa9f6b5d9c5ef)|catalog|[d8dc111a63](https://github.com/juglanshutao-sudo/codex-random/commit/d8dc111a63f35a638161e3e213c39d86c5ad3454)|catalog|

累计 24 项独立初审签派，每次终验另按表内实际任务登记。共同登记采用正常快进推送、冲突后重新比对，并回读每份事件标识。两次选题提交为 [3ea6912ee0](https://github.com/juglanshutao-sudo/codex-random/commit/3ea6912ee03b7d38ff26d6c482ebe2d5351f0fc5)、[8f538e8abe](https://github.com/juglanshutao-sudo/codex-random/commit/8f538e8abe509b97a37a508bf4c95131ab919a6a)。

## 核验与保存

在仓库根目录运行第一条命令，核对槽位、版本、评审角色、演示文件和 16 套核心测试。批次下载包也支持这条命令。第二条命令在完整仓库中检查全库索引。[本次逐项复跑输出](verification.txt)。浏览器桌面与窄屏操作、PDF 重开、完整实验复跑及其依赖记录在项目 README 和独立报告中。

```sh
python3 -B _lab/batches/20261201-6f39c2/verify.py --tests
python3 -B _lab/catalog/build.py --check
```

代码分支为 `lab/20261201-6f39c2`，合入目标为 `main`。批次分支的保存回执提供主分支合入提交、远端实际读回提交与 16 个项目的目录树哈希。[远端核对回执](https://github.com/juglanshutao-sudo/codex-random/blob/lab/20261201-6f39c2/_lab/batches/20261201-6f39c2/remote-save.json)。

## 独立体验覆盖与边界

|项目|实际复核|尚未覆盖|
|---|---|---|
|P09 果园|独立看桌面、手机与通关截图，Chromium 操作四关、320 像素窄屏及双标签恢复|物理触屏、读屏软件、真人难度评估|
|P10 千花玻璃|独立看三幅导出作品，操作移动端编辑与下载，核对 1,425 个内点的取色与配方|真人辨识率、实体玻璃|
|P11 双人案|独立打开两案 12 张 A4，扮演两角各走一条新的获胜路径|实体打印与真人双人试玩|
|P12 中轴诗|独立操作键盘、改选字位、下载和查原句，重新打开最长 32 行的两张 A4|实体印刷、课堂使用和审美偏好|
|P13 影像修补|独立查看重建图与细节图，重跑四种掩膜、三个种子的基线|只用了一张留出照片，尚无档案员或真人感知评分|

相关材料包括[执行环境](environment.md)、[候选池](candidates.json)、[查重决定](discovery.md)与[全库分类目录](https://github.com/juglanshutao-sudo/codex-random/blob/main/_lab/catalog/README.md)。物理设备、实体印刷与真人试玩依各项目记录为准；本批以软件运行、浏览器操作、可重复实验或数字印件验证其声明的范围。
