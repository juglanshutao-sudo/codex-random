# 实验室批次 20261201-6e0609a3

[立项、配额与并发安排](charter.md) · [远端已接纳的共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/a65fb078128752e23788eda725df4ec473ae3794/registry/20261201-6e0609a3) · [统一作品索引](../../catalog/README.md)

已达研发及审查标准 **0/16**；其中探索 **0/4**，需求依据达标 **0/4**。各项版本和可运行入口如下。完成口径包括适用的独立评审与修正复验，批次整体交付还需默认分支整合与远端核对。

| 槽位 | 作品 | 类别 | 机制 | 状态 | 可核实资料 |
|---|---|---|---|---|---|
| P01 | [Gap Atlas · 不等间隔采样的缺测重建](../../../gap-atlas--6e0609a3--p01/) | F | PCHIP 与分段线性插值在成对可见数据上重建留出真值 | V1 已冻结，独立审查中 | [演示](../../../gap-atlas--6e0609a3--p01/evidence/effects.png) · [51a850e](https://github.com/juglanshutao-sudo/codex-random/commit/51a850e7e1a0a906618bdd695485a61ea0de480d) |
| P02 | [小样本基尼系数实验室](../../../gini-lens--6e0609a3--p02/) | F | 配对模拟经验 Gini、有限样本缩放与留一法偏差校正，扫尾厚度与零膨胀 | V1 已冻结，独立审查中 | [演示](../../../gini-lens--6e0609a3--p02/evidence/canonical/bias-atlas.png) · [65f3072](https://github.com/juglanshutao-sudo/codex-random/commit/65f307212a62cd7001360fa37ab069b55b0af9b4) |
| P03 | [穿越曲线 · Crossing Curve](../../../crossing-curve--6e0609a3--p03/) | F | Newman–Ziff 增量并查集首次连通阈值与独立定占据 BFS 对照 | V1 已冻结，独立审查中 | [演示](../../../crossing-curve--6e0609a3--p03/evidence/crossing.png) · [dd17269](https://github.com/juglanshutao-sudo/codex-random/commit/dd17269ebcb8c5a1a83532358913e0339c4cbaf5) |
| P04 | [块长与覆盖率 · Block Season](../../../block-season--6e0609a3--p04/) | F | 平稳 AR(1) 的 IID、自助非重叠块与移动块估计，解析方差校准 | V1 已冻结，独立审查中 | [演示](../../../block-season--6e0609a3--p04/evidence/coverage.png) · [522b56f](https://github.com/juglanshutao-sudo/codex-random/commit/522b56f55c4fc267b8c75e5ce89da8688bcbc607) |
| P05 | [Keybed Map · SFZ 采样区审计](../../../keybed-map--6e0609a3--p05/) | C | 显式支持的 SFZ 组与区继承及闭区间覆盖，输出未覆盖、重叠和条件诊断 | V1 已冻结，独立审查中 | [演示](../../../keybed-map--6e0609a3--p05/evidence/v1-audit.txt) · [c0f219d](https://github.com/juglanshutao-sudo/codex-random/commit/c0f219d98d5f92b7e21936719442c2463673797f) |
| P06 | [HDU Ledger · FITS 传输校验清单](../../../hdu-ledger--6e0609a3--p06/) | C | 2880 字节布局与一补和 CHECKSUM/DATASUM 验证 | V1 已冻结，独立审查中 | [演示](../../../hdu-ledger--6e0609a3--p06/docs/v1.md) · [323f4b8](https://github.com/juglanshutao-sudo/codex-random/commit/323f4b85a689a0e66989e951986987e6294bbeb2) |
| P07 | [Ogg Stitch](../../../ogg-stitch--6e0609a3--p07/) | C | 按序列号、分段表和 continuation 状态重建包，核验页 CRC 与序号 | V1 已冻结，独立审查中 | [演示](../../../ogg-stitch--6e0609a3--p07/evidence/intact.txt) · [3a9b92b](https://github.com/juglanshutao-sudo/codex-random/commit/3a9b92b13d809a0f8f86fb83d585fda0d9ce782f) |
| P08 | [Traverse Book · 导线平差工作底稿](../../../traverse-book--6e0609a3--p08/) | C | Bowditch 按边长分摊坐标闭合差，重建站点和闭合报告 | V1 已冻结，独立审查中 | [演示](../../../traverse-book--6e0609a3--p08/demo/willis-report/legs.csv) · [0756f24](https://github.com/juglanshutao-sudo/codex-random/commit/0756f248850763f04b56b7e5257739d0738264eb) |
| P09 | [半转邮路 · Halfturn Courier](../../../halfturn-courier--6e0609a3--p09/) | B | 莫比乌斯格带将位置与手性联动，门约束需要带方向状态搜索 | V1 已冻结，独立审查中 | [演示](../../../halfturn-courier--6e0609a3--p09/Halfturn-Courier.zip) · [cd426fe](https://github.com/juglanshutao-sudo/codex-random/commit/cd426fe9d0c4f57cddba49ad6d3580b01cdb02d9) |
| P10 | [Cushion Run · 库边连线](../../../cushion-run--6e0609a3--p10/) | B | 确定性滑盘镜面反射与扫掠碰撞，根据触碰顺序推进关卡 | V1 已冻结，独立审查中 | [演示](../../../cushion-run--6e0609a3--p10/index.html) · [ebfd4e1](https://github.com/juglanshutao-sudo/codex-random/commit/ebfd4e16c2753627717d0870a047f4ebc74ec94d) |
| P11 | Kerf Tree | D | 有锯缝的递归断头切割、输出可独立复核的二叉裁切树与余料 | 已登记，排队开发 | 见共同登记 |
| P12 | [Lantern Gores · 球形纸灯笼裁片](../../../lantern-gores--6e0609a3--p12/) | D | 按球面纬线保宽的展开分瓣，外扩胶边与配准刻痕，分页印版 | V1 已冻结，独立审查中 | [演示](../../../lantern-gores--6e0609a3--p12/demo/300mm-a4/pattern.pdf) · [fdebc26](https://github.com/juglanshutao-sudo/codex-random/commit/fdebc268643e2a597c1fe389745dc9847a5a50c0) |
| P13 | [Partner Witness · 查一对人能否出现在稳定匹配里](../../../partner-witness--6e0609a3--p13/) | G | 移除指定对后由两端诱发双边截断、解剩余实例、回填并核验阻挡对，输出完整可行伴侣图 | V1 已冻结，独立审查中 | [演示](../../../partner-witness--6e0609a3--p13/examples/holes-atlas.json) · [970834d](https://github.com/juglanshutao-sudo/codex-random/commit/970834d94f9747a6120c6dbd88b5e37313f6eb2a) |
| P14 | Footfall Press | D | 有限语法按剩余韵律状态计数或加权，按可完成分支抽样 | 已登记，排队开发 | 见共同登记 |
| P15 | Bucket Join | G | Grace 分桶散列连接，极端热点组通过有界磁盘重放 | 已登记，排队开发 | 见共同登记 |
| P16 | Spillway IR | G | 直线 SSA 活跃区间、线性扫描、显式栈槽溢出和载入，双解释器对照 | 已登记，排队开发 | 见共同登记 |
