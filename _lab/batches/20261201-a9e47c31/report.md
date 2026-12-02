# 批次 20261201-a9e47c31

16 个项目均通过独立评审和最终复验，共有 25 份项目评审报告。四项探索研究各有三名独立评审。需求配额按四项带实际工作流程依据的 C 类工具计算。

登记序号 866–881。[远端登记事务](https://github.com/juglanshutao-sudo/codex-random/commit/19ba21bc75c7cc39157014ca3ca8cbeaff4e5af3) · [备选比较和运行环境](discovery.md) · [批次工作分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-a9e47c31)

并发上限为 1 位批次主控和 6 个子任务。每个项目的目录使用独立写入边界，评审不修改所评实现。版本和发现、修复与复验过程以项目说明和评审报告为准。P03 初选的席位实验在远端登记竞争期间遇到重复，保留试验记录，不计入交付。

## 从这里体验

1. [潮间盐田](../../../salt-pans--a9e47c31--p09/README.md)可直接照说明在浏览器重放一季十二步满单局。先在第一天耙盐，再看看把泵量调成 5 L 会怎样改变可供货的日期。
2. [晚祷窗花](../../../disk-vespers--a9e47c31--p10/evidence/folio.webp)的三张成品可直接查看。每张 SVG 都内嵌生成配方，可在本地逐字节重印。
3. [帷幕问卷](../../../veil-survey--a9e47c31--p03/README.md)从四个人的问卷开始，展示为何相同隐私预算下，换一种估计规则就能改变误差排名。

![晚祷窗花三联实机预览](../../../disk-vespers--a9e47c31--p10/evidence/folio.webp)

## 项目与证据

| 槽位 | 成果 | 类别 | 核心机制 | 可复核的结果 | 研发状态 | 体验与依据 | 独立评审任务 |
|---|---|---|---|---|---|---|---|
| P01 | [别名表的重建成本 · Alias Toll](../../../alias-toll--a9e47c31--p01/) | F | 整数别名表与前缀二分的构造和查询成本分解 | 在本机 4,096 类稠密权重的细网格上，从每轮 14,336 抽起，别名法在后续已测点持续胜出。 | 已通过独立评审与复验 | [体验或数据](../../../alias-toll--a9e47c31--p01/evidence/focus-report.txt) · [需求或价值](../../../alias-toll--a9e47c31--p01/DESIGN.md) | [p04](../../../alias-toll--a9e47c31--p01/docs/review-p04.md) [p05](../../../alias-toll--a9e47c31--p01/docs/review-p05.md) [p06](../../../alias-toll--a9e47c31--p01/docs/review-p06.md) |
| P02 | [两次观测之间 · Brownian Barrier](../../../brownian-barrier--a9e47c31--p02/) | F | 同一路径端点配对，布朗桥条件越界概率与离散监测，解析首达作锚 | 上界为 1、按 64 段观测时，离散越界估计为 0.285095，布朗桥为 0.318563，解析值为 0.317311。 | 已通过独立评审与复验 | [体验或数据](../../../brownian-barrier--a9e47c31--p02/evidence/main/summary.csv) · [需求或价值](../../../brownian-barrier--a9e47c31--p02/PREREG.md) | [p04](../../../brownian-barrier--a9e47c31--p02/docs/review-p04.md) [p05](../../../brownian-barrier--a9e47c31--p02/docs/review-p05.md) [p06](../../../brownian-barrier--a9e47c31--p02/docs/review-p06.md) |
| P03 | [帷幕问卷 · Veil Survey](../../../veil-survey--a9e47c31--p03/) | F | 等隐私比约束下对称 Warner 与不对称强迫应答通道的精确二项风险、裁剪偏差与不合规敏感性 | 精确复现 756 行误差表和 168 对扩展结果，给出改变估计规则后排名反转的四人例子。 | 已通过独立评审与复验 | [体验或数据](../../../veil-survey--a9e47c31--p03/evidence/comparison.txt) · [需求或价值](../../../veil-survey--a9e47c31--p03/PROTOCOL.md) | [p01](../../../veil-survey--a9e47c31--p03/docs/review-p01.md) [p02](../../../veil-survey--a9e47c31--p03/docs/review-p02.md) [p04](../../../veil-survey--a9e47c31--p03/docs/review-p04.md) |
| P04 | [磁臂日程 · Lift Calendar](../../../lift-calendar--a9e47c31--p04/) | F | 到时请求驱动的 LOOK 和冻结批次扫描，实测运动距离与尾部等待 | 32 组热点请求中，冻结批次使最长等待下降 10 组、持平 20 组、上升 2 组。未达到预设的 24 组。 | 已通过独立评审与复验 | [体验或数据](../../../lift-calendar--a9e47c31--p04/evidence/example-frozen.csv) · [需求或价值](../../../lift-calendar--a9e47c31--p04/PREREG.md) | [p01](../../../lift-calendar--a9e47c31--p04/docs/review-p01.md) [p02](../../../lift-calendar--a9e47c31--p04/docs/review-p02.md) [p03](../../../lift-calendar--a9e47c31--p04/docs/review-p03.md) |
| P05 | [归档硬链接图 · Tar Link Map](../../../tar-link-map--a9e47c31--p05/) | C | 按归档时间模拟同名重用与硬链接附着的逻辑 inode 群组 | 24 次 GNU tar 完整恢复和 4 次选择性恢复，对照了恢复后的文件内容和硬链接关系。 | 已通过独立评审与复验 | [体验或数据](../../../tar-link-map--a9e47c31--p05/evidence/selection.txt) · [需求或价值](../../../tar-link-map--a9e47c31--p05/DESIGN.md) | [p06](../../../tar-link-map--a9e47c31--p05/docs/review-p06.md) |
| P06 | [拼幅溯源簿 · Seam Ledger](../../../geotiff-nodata--a9e47c31--p06/) | C | 调和中心与角点原点，逐格记录覆盖与空值冲突 | 两块地形拼接产生 62 个重叠格、1 个冲突。GDAL 回读并逐格核对 384 个高程。 | 已通过独立评审与复验 | [体验或数据](../../../geotiff-nodata--a9e47c31--p06/examples/first/manifest.json) · [需求或价值](../../../geotiff-nodata--a9e47c31--p06/DESIGN.md) | [p05](../../../geotiff-nodata--a9e47c31--p06/docs/review-p05.md) [p07](../../../geotiff-nodata--a9e47c31--p06/docs/review-p07.md) |
| P07 | [轨内刻度 · FLAC Cuesmith](../../../flac-cuesmith--a9e47c31--p07/) | C | 逐块解读原生 FLAC CUESHEET，累加轨偏移与索引样本偏移，核查 lead-out 与总长 | 5 个连续区间覆盖 176,400 个采样帧，拼接后的解码 PCM 与整轨逐字节相同。 | 已通过独立评审与复验 | [体验或数据](../../../flac-cuesmith--a9e47c31--p07/examples/regions.csv) · [需求或价值](../../../flac-cuesmith--a9e47c31--p07/README.md) | [p08](../../../flac-cuesmith--a9e47c31--p07/docs/review-p08.md) |
| P08 | [数据库空间账单 · SQLite B-tree Map](../../../sqlite-btree-map--a9e47c31--p08/) | C | 从 SQLite 页头和 cell 指针追踪记录溢出链，核算可用空间和跨页载荷 | 在真实 PROJ 数据库上与 SQLite 的 dbstat 核对 2,285 页，识别出最大对象占 306 页。 | 已通过独立评审与复验 | [体验或数据](../../../sqlite-btree-map--a9e47c31--p08/evidence/proj-verification.json) · [需求或价值](../../../sqlite-btree-map--a9e47c31--p08/README.md) | [p07](../../../sqlite-btree-map--a9e47c31--p08/docs/review-p07.md) |
| P09 | [潮间盐田 · Salt Pans](../../../salt-pans--a9e47c31--p09/) | B | 有限轮次在相邻池间搬运盐水，守恒输送与饱和析晶，竞争订单 | 桌面跑通十二步满单局、失败局和跨浏览器回放，另有触屏操作测试和实录短片。 | 已通过独立评审与复验 | [体验或数据](../../../salt-pans--a9e47c31--p09/evidence/season-demo.webm) · [需求或价值](../../../salt-pans--a9e47c31--p09/evidence/design.md) | [p10](../../../salt-pans--a9e47c31--p09/docs/review-p10.md) |
| P10 | [晚祷窗花 · Disk Vespers](../../../disk-vespers--a9e47c31--p10/) | A | 沿双曲三角几何测地边反射基本装饰单元，按词深、奇偶、边界可见度填充彩色圆盘 | 三幅成品分别由 1,504、1,722 和 1,602 个双曲三角形生成，配方可逐字节重印 SVG。 | 已通过独立评审与复验 | [体验或数据](../../../disk-vespers--a9e47c31--p10/evidence/folio.webp) · [需求或价值](../../../disk-vespers--a9e47c31--p10/docs/design.md) | [p09](../../../disk-vespers--a9e47c31--p10/docs/review-p09.md) |
| P11 | [Needle Align · 双语句段对齐](../../../needle-align--a9e47c31--p11/) | E | 用平行例句学习长度比例与离散合并先验，动态规划对齐双语文本并输出歧义 | 留出集的 48 个标注链接中，学习参数命中 46 个，固定参数命中 45 个。 | 已通过独立评审与复验 | [体验或数据](../../../needle-align--a9e47c31--p11/examples/review.tmx) · [需求或价值](../../../needle-align--a9e47c31--p11/README.md) | [p12](../../../needle-align--a9e47c31--p11/docs/review-p12.md) |
| P12 | [Quorum Map · 法定集合检查器](../../../quorum-map--a9e47c31--p12/) | G | 对嵌套阈值拓扑枚举最小法定集合，给出不相交见证与失效割集 | 200 个随机策略上逐子集核对 12,800 次真值，另核对 600 个交集关系。 | 已通过独立评审与复验 | [体验或数据](../../../quorum-map--a9e47c31--p12/evidence/shared.certificate.json) · [需求或价值](../../../quorum-map--a9e47c31--p12/README.md) | [p11](../../../quorum-map--a9e47c31--p12/docs/review-p11.md) |
| P13 | [套印工房 · Pullproof](../../../ink-subsets--a9e47c31--p13/) | D | 以油墨减色叠印预测对输入颜色作离散子集分解，导出逐色雕刻掩模与错位校样 | 用 4×4 像素图指定 170 mm 图幅，导出三页 A4 PDF，三页图像宽均约 170.05 mm。 | 已通过独立评审与复验 | [体验或数据](../../../ink-subsets--a9e47c31--p13/evidence/tidal-heron-folio.pdf) · [需求或价值](../../../ink-subsets--a9e47c31--p13/docs/design.md) | [p14](../../../ink-subsets--a9e47c31--p13/docs/review-p14.md) |
| P14 | [Glacier Core · 粒雪柱年代剖面](../../../glacier-core--a9e47c31--p14/) | F | 随年积累与保质量的密度演化把层水当量映射成深度和年代区间 | 24 年教学情景形成 23 层，累计质量 7,420 kg/m²，取芯区间可跨越无沉积年份。 | 已通过独立评审与复验 | [体验或数据](../../../glacier-core--a9e47c31--p14/examples/drift-ridge/profile.svg) · [需求或价值](../../../glacier-core--a9e47c31--p14/docs/references.md) | [p13](../../../glacier-core--a9e47c31--p14/docs/review-p13.md) |
| P15 | [Split Pot · 分港](../../../split-pot--a9e47c31--p15/) | B | 一人将异质物品划成三包、对手以有限行动先取或延后，连续轮资源延续 | 独立评审重算 72 局、720 个决定，并走完胜、负、和局及回放。 | 已通过独立评审与复验 | [体验或数据](../../../split-pot--a9e47c31--p15/evidence/v3/desktop.png) · [需求或价值](../../../split-pot--a9e47c31--p15/docs/design.md) | [review15](../../../split-pot--a9e47c31--p15/docs/review-review15.md) |
| P16 | [De Bruijn Lock · 绑定与归约见证](../../../debruijn-lock--a9e47c31--p16/) | G | 把有名 lambda 项转换为 de Bruijn 索引，移位替换与逐步规约，回译避免捕获 | 独立差分程序通过 128 次 CLI 调用核对 402 步归约，另检验语法错误和步数预算。 | 已通过独立评审与复验 | [体验或数据](../../../debruijn-lock--a9e47c31--p16/evidence/successor.json) · [需求或价值](../../../debruijn-lock--a9e47c31--p16/docs/design.md) | [review16](../../../debruijn-lock--a9e47c31--p16/docs/review-review16.md) |

类型 A 视觉艺术，B 游戏，C 实用软件，D 创作工具，E AI，F 工程科研，G 基础系统。

源码目录含启动方法与使用范例。运行 python3 _lab/batches/20261201-a9e47c31/verify.py 检查本批身份、版本、评审角色和证据路径。全局作品入口由 _lab/catalog/build.py 基于当时交付分支记录生成。

## 验证与保存

[干净源码复验记录](verification/)来自已提交源码的临时解包。每个槽位的日志列出确切版本、命令、退出状态和输出。项目 README 另载最初假设、原始样本、评审问题和修复后的复验。

[查看默认分支作品索引](../../../_lab/catalog/README.md) · [查看持续保存的交付回执](https://github.com/juglanshutao-sudo/codex-random/blob/lab/coordination/registry/20261201-a9e47c31/integration.md)
