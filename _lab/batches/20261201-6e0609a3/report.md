# 实验室批次 20261201-6e0609a3

[启动记录与避重依据](charter.md) · [共同登记 321–336](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-6e0609a3) · [统一作品目录](../../catalog/README.md)

研发与独立验收通过 **16/16**。探索项目 **4/4**，按实际需求计入配额的实用工具 **4/4**。类别 B 为游戏，C 为实用软件，D 为创作工具，F 为工程与科研，G 为基础系统。

## 从哪里开始

- 想先玩一关，选 P09《半转邮路》。解压离线包后从翻面接缝开始，回放里可以逐步试着预测下一步转向。
- 想看一个研究结论如何经受反例，选 P03《穿越曲线》。它将方差降低拆成样本分配和条件期望两个可复算的部分。
- 想试实务工具，选 P08《导线手簿》。有原始实测数据、已发表的坐标与逐站误差，可以对照再测结果。

| 槽位及源码 | 类别 | 核心机制 | 可以亲自核对什么 | 版本与证据 |
|---|---|---|---|---|
| [P01 Gap Atlas](../../../gap-atlas--6e0609a3--p01/) | F | PCHIP 与分段线性插值在成对可见数据上重建留出真值 | 噪声增加到什么程度，高阶插值的优势会翻转？查看同一条真值曲线的 192 条成对噪声轨迹。 | [V3](https://github.com/juglanshutao-sudo/codex-random/commit/9d62cb26ab8435147324ce91bf822187bc4dbd65) · [成品或实测](../../../gap-atlas--6e0609a3--p01/evidence/effects.png) · [独立验收](../../../gap-atlas--6e0609a3--p01/docs/reviews/README.md) |
| [P02 Gini Lens](../../../gini-lens--6e0609a3--p02/) | F | 配对模拟经验 Gini、有限样本缩放与留一法偏差校正，扫尾厚度与零膨胀 | 输入自己的小样本，逐户删除并查看哪些收入推动不平等指标。 | [V3](https://github.com/juglanshutao-sudo/codex-random/commit/66fb8178a282d93e1cb159d1af9ecf187a372d03) · [成品或实测](../../../gini-lens--6e0609a3--p02/evidence/canonical/bias-atlas.png) · [独立验收](../../../gini-lens--6e0609a3--p02/docs/reviews/README.md) |
| [P03 Crossing Curve](../../../crossing-curve--6e0609a3--p03/) | F | Newman–Ziff 增量并查集首次连通阈值与独立定占据 BFS 对照 | 在每一点复用同一批格网，分清方差减少有多少来自算法、有多少来自每点分到的样本。 | [V3](https://github.com/juglanshutao-sudo/codex-random/commit/de74f5b86e8c06cfaa73f5b63f0ad86267f64905) · [成品或实测](../../../crossing-curve--6e0609a3--p03/evidence/crossing.png) · [独立验收](../../../crossing-curve--6e0609a3--p03/docs/reviews/README.md) |
| [P04 Block Season](../../../block-season--6e0609a3--p04/) | F | 平稳 AR(1) 的 IID、自助非重叠块与移动块估计，解析方差校准 | 用解析协方差核对重抽样。86,400 条区间让人能区分标准误偏小与覆盖不足。 | [V3](https://github.com/juglanshutao-sudo/codex-random/commit/96bf4506440aef4d4d4c1ea7622da53f4339496f) · [成品或实测](../../../block-season--6e0609a3--p04/evidence/coverage.png) · [独立验收](../../../block-season--6e0609a3--p04/docs/reviews/README.md) |
| [P05 Keybed Map](../../../keybed-map--6e0609a3--p05/) | C | 显式支持的 SFZ 组与区继承及闭区间覆盖，输出未覆盖、重叠和条件诊断 | 查一次按键会触发哪些采样，连同跨文件继承的力度边界一起定位。 | [V3](https://github.com/juglanshutao-sudo/codex-random/commit/c1ac513d45a772ec371f46e08d0d1d5239738209) · [成品或实测](../../../keybed-map--6e0609a3--p05/evidence/v1-audit.txt) · [独立验收](../../../keybed-map--6e0609a3--p05/docs/reviews/README.md) |
| [P06 HDU Ledger](../../../hdu-ledger--6e0609a3--p06/) | C | 2880 字节布局与一补和 CHECKSUM/DATASUM 验证 | 从同一份 FITS 中区分校验缺失、损坏和完整的 HDU，并检查一批档案的读取状态。 | [V4](https://github.com/juglanshutao-sudo/codex-random/commit/3641c40c55cd9c240c978628a686c9447c9f6d4c) · [成品或实测](../../../hdu-ledger--6e0609a3--p06/docs/v1.md) · [独立验收](../../../hdu-ledger--6e0609a3--p06/docs/reviews/README.md) |
| [P07 Ogg Stitch](../../../ogg-stitch--6e0609a3--p07/) | C | 按序列号、分段表和 continuation 状态重建包，核验页 CRC 与序号 | 追踪坏页对交织音轨的实际影响，比较重分页前后保留了哪些包。 | [V3](https://github.com/juglanshutao-sudo/codex-random/commit/d8cabc48761fb01a08365e666ea8f3fed94f45bc) · [成品或实测](../../../ogg-stitch--6e0609a3--p07/evidence/intact.txt) · [独立验收](../../../ogg-stitch--6e0609a3--p07/docs/reviews/README.md) |
| [P08 Traverse Book](../../../traverse-book--6e0609a3--p08/) | C | Bowditch 按边长分摊坐标闭合差，重建站点和闭合报告 | 用公开的 Willis Street 实测数据重算逐站改正，检查复测如何移动每个测站。 | [V3](https://github.com/juglanshutao-sudo/codex-random/commit/e1a55e932f25af8de3b48268f3877397b5736b38) · [成品或实测](../../../traverse-book--6e0609a3--p08/demo/willis-report/legs.csv) · [独立验收](../../../traverse-book--6e0609a3--p08/docs/reviews/README.md) |
| [P09 Halfturn Courier](../../../halfturn-courier--6e0609a3--p09/) | B | 莫比乌斯格带将位置与手性联动，门约束需要带方向状态搜索 | 先走过一次莫比乌斯接缝，再复盘同一个左转为何改变方向。 | [V3](https://github.com/juglanshutao-sudo/codex-random/commit/ca503f3558e083d7efa8814e1bdf8ab0857bf148) · [成品或实测](../../../halfturn-courier--6e0609a3--p09/Halfturn-Courier.zip) · [独立验收](../../../halfturn-courier--6e0609a3--p09/docs/reviews/README.md) |
| [P10 Cushion Run](../../../cushion-run--6e0609a3--p10/) | B | 确定性滑盘镜面反射与扫掠碰撞，根据触碰顺序推进关卡 | 完成五关弹盘后逐次查看碰库、触靶与落袋的位置，导出自己的杆谱。 | [V3](https://github.com/juglanshutao-sudo/codex-random/commit/61804bd7a576e3e2f809c9915ffa0f052b0a46be) · [成品或实测](../../../cushion-run--6e0609a3--p10/index.html) · [独立验收](../../../cushion-run--6e0609a3--p10/docs/reviews/README.md) |
| [P11 Kerf Tree](../../../kerf-tree--6e0609a3--p11/) | D | 有锯缝的递归断头切割、输出可独立复核的二叉裁切树与余料 | 从木板和毛坯尺寸生成实际可顺序执行的工单，沿每刀核对余料尺寸。 | [V3](https://github.com/juglanshutao-sudo/codex-random/commit/d8cc785b2ab10f4cdb20195d8bda20c51dcd0382) · [成品或实测](../../../kerf-tree--6e0609a3--p11/demo/nestbox.cards.pdf) · [独立验收](../../../kerf-tree--6e0609a3--p11/docs/reviews/README.md) |
| [P12 Lantern Gores](../../../lantern-gores--6e0609a3--p12/) | D | 按球面纬线保宽的展开分瓣，外扩胶边与配准刻痕，分页印版 | 打开可打印纸模，在数字拼页上移动一张纸，观察切割轮廓从何处开始断开。 | [V4](https://github.com/juglanshutao-sudo/codex-random/commit/c168c9187e699857920f0f90596d25e5c76ff522) · [成品或实测](../../../lantern-gores--6e0609a3--p12/demo/360mm-letter/pattern.pdf) · [独立验收](../../../lantern-gores--6e0609a3--p12/docs/reviews/README.md) |
| [P13 Partner Witness](../../../partner-witness--6e0609a3--p13/) | G | 移除指定对后由两端诱发双边截断、解剩余实例、回填并核验阻挡对，输出完整可行伴侣图 | 检查排名中间的某位伴侣是否可行，并读取拒绝发生时双方的排名。 | [V3](https://github.com/juglanshutao-sudo/codex-random/commit/39811e44dc954e7ccc48cf8281d9abb3eacd5d0b) · [成品或实测](../../../partner-witness--6e0609a3--p13/evidence/v3-contested.txt) · [独立验收](../../../partner-witness--6e0609a3--p13/docs/reviews/README.md) |
| [P14 Footfall Press](../../../footfall-press--6e0609a3--p14/) | D | 有限语法按剩余韵律状态计数或加权，按可完成分支抽样 | 修改小词库后重印诗集，查看格律、押韵与训练样句如何改变可选诗行。 | [V3](https://github.com/juglanshutao-sudo/codex-random/commit/ce603557a53e4326074fbc73e020cdadbaf5c0d6) · [成品或实测](../../../footfall-press--6e0609a3--p14/examples/lock.md) · [独立验收](../../../footfall-press--6e0609a3--p14/docs/reviews/README.md) |
| [P15 Bucket Join](../../../bucket-join--6e0609a3--p15/) | G | Grace 分桶散列连接，极端热点组通过有界磁盘重放 | 给合并相同键的两张表设很小的内存预算，用行级输出检验重复值的所有配对。 | [V3](https://github.com/juglanshutao-sudo/codex-random/commit/dd0e6554692e539888aa06bd97d48eb6eda37068) · [成品或实测](../../../bucket-join--6e0609a3--p15/evidence/demo.txt) · [独立验收](../../../bucket-join--6e0609a3--p15/docs/reviews/README.md) |
| [P16 Spillway IR](../../../spillway-ir--6e0609a3--p16/) | G | 直线 SSA 活跃区间、线性扫描、显式栈槽溢出和载入，双解释器对照 | 在三个寄存器上运行会溢出的整数程序，用并排计数检查重新载入减少多少。 | [V3](https://github.com/juglanshutao-sudo/codex-random/commit/bbc76f5f57b41d4771a74fc05bb7e588c84ec4ec) · [成品或实测](../../../spillway-ir--6e0609a3--p16/evidence/pressure-trace.txt) · [独立验收](../../../spillway-ir--6e0609a3--p16/docs/reviews/README.md) |

## 组织、验证与边界

在 Linux 云环境运行，共 16 位不同的项目负责人。主智能体和子智能体的同时活动上限为 7，开发、评审、整改和复测分波共用这些席位。四项研究各有三名独立评审，分别查证问题与来源、方法与实现、复现与反例。其余每项有一名独立评审。两个游戏另保留先看真实截图的盲审记录。表中版本链接绑定被审源码，项目中的签署报告给出反例、操作和复测。项目元数据与汇总链接在评审后补入。

游戏运行证据来自 Chromium 桌面和模拟手机视口及触摸输入。纸模使用实际导出的 PDF 重新栅格拼接，裁切工单使用数字板材和逐刀库存复核。实体手机、实物粘接和实物锯切仍待验证。寄存器项目测量自定义机器的指令数。各项依赖、数据来源和适用范围见各自 README。

批次复核另外从干净源码按读者入口运行。P09 的源码和 ZIP 内的独立 HTML 均以本机 HTTP 运行通过。当前托管 Chromium 的策略阻止直接导航到 file://，该启动方式未在此环境验证。[逐项目命令及结果](verification.md)
