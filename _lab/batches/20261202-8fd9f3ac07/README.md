# 自主研发实验室 · 20261202-8fd9f3ac07

本批交付 **16/16 项**，涵盖七类作品。四项探索研究完成了假设检验和三方独立复现或方法审查。八项有可追溯的需求依据，其中包含全部四项实用软件。所有项目均已在 GitHub 默认分支逐目录回读。

[分类目录与运行方式](gallery.md) · [仓库总索引](https://github.com/juglanshutao-sudo/codex-random/blob/main/_lab/catalog/README.md) · [共同登记与选题依据](selection.md) · [24 份独立签署记录](reviews/)

## 从哪里开始

- 想先玩一局，可以打开《断层对弈》，下一盘后在终局选择「分析本局」，看首次失机时能走哪一刀。[玩法与启动](../../../faultline-duel--8fd9--p10/) · [实际复盘画面](../../../faultline-duel--8fd9--p10/evidence/v3-desktop-strategy.png)
- 想看一件完成的作品，可以打开《窗后城》的修琴师专版，再把同一 SVG 导回工作室，回到这户人家和选中的时刻。[四时窗记](../../../night-facades--8fd9--p11/evidence/v3/household.svg) · [工作室](../../../night-facades--8fd9--p11/)
- 想复核研究，从《编号尽头》固定与连续查看区间的同组实验开始；若偏好现成音频，可以直接听《钟楼谱局》的个人练习。[逐次查看实验](../../../serial-horizon--8fd9--p01/evidence/sequential.csv) · [第 6 号钟练习音轨](../../../tower-method--8fd9--p09/examples/classroom/practice.mp3)

## 逐项交付

项目名通向源码和启动说明。证据列通向实际产物或原始测量，版本列通向受审代码提交。

| 槽位 · 项目 | 类别 | 体验与核心机制 | 实测与产物 | 状态 / 受审版本 |
|---|---|---|---|---|
| P01 [编号尽头](../../../serial-horizon--8fd9--p01/) | 工程与科研 | 有限总体最大编号与逐次覆盖 | N=100 连看十次，固定区间全程覆盖 78.88%，分配误差预算后为 97.56%。末步平均跨度从 29.92 增至 60.38。 [实物或测量](../../../serial-horizon--8fd9--p01/evidence/sequential.csv) | 已交付 · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/1b535c3cce1b91119666fa4dc8eab2619119b0ce) |
| P02 [寄存器普查](../../../sketch-census--8fd9--p02/) | 基础系统 | HLL 小基数修正与有限哈希饱和 | 160 个元素时修正将相对 RMSE 从 11.95% 提至 13.36%。10 位哈希、8,192 个元素时 Ertl 估计仅 2/64 个种子有限。 [实物或测量](../../../sketch-census--8fd9--p02/RESULTS.md) | 已交付 · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/34d892f5b93812e84f117f96d4799bd9e0472b27) |
| P03 [并路电阻簿](../../../current-weave--8fd9--p03/) | 工程与科研 | 精确电阻网络与删边敏感度 | 31 个网络共删边 268 次。239 个有限变化与重新解方程完全相等，另区分桥边断路和无负载桥边。 [实物或测量](../../../current-weave--8fd9--p03/evidence/mechanism/predictions.csv) | 已交付 · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/5f9f5a9eb2c15a85fa6fe44e885d68d307e403a1) |
| P04 [重根清点](../../../root-census--8fd9--p04/) | 工程与科研 | 有理 Sturm 隔离、重数与证书 | 独立验证 104 份证书及按案例累计的 139 条根记录。五个单根落在一格时，扫描只发现一个。 [实物或测量](../../../root-census--8fd9--p04/results/stress.csv) | 已交付 · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/ee37e5d9c66c749c4855d4bcd57ff21a19352a25) |
| P05 [字幕断行尺](../../../cue-measure--8fd9--p05/) | 实用软件 | 保留时间码、说话人和字体宽度的字幕断行 | 播放器重开 14 条 Sintel 字幕。相同字符数的窄字与宽字占用约 53 与 190 像素，双人对白保留两行。 [实物或测量](../../../cue-measure--8fd9--p05/evidence/sintel-pixel-proof.json) | 已交付 · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/a6a1a134b9084c5d6d0b385cdf689e6e118eb33b) |
| P06 [卷页编目](../../../canvas-folio--8fd9--p06/) | 实用软件 | 扫描馆藏的固定页标识、多语转录与嵌套目录 | 册页重排后，Mirador 4.3.0 仍能从章节目录打开正确扫描；重复语言变体被拒绝。 [实物或测量](../../../canvas-folio--8fd9--p06/evidence/mirador-west.png) | 已交付 · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/86180b4f089474cdd533a21158bff441440ad859) |
| P07 [图幅落界](../../../raster-footfall--8fd9--p07/) | 实用软件 | 旋转栅格的像元边界与子图定位文件 | 两个旋转窗口的六个仿射系数与 GDAL 相同；在 10⁻¹⁰⁰ 与 9×10¹⁰⁰ 两个尺度两级裁切后仍能精确重开。 [实物或测量](../../../raster-footfall--8fd9--p07/evidence/window.json) | 已交付 · [V3.1](https://github.com/juglanshutao-sudo/codex-random/commit/1aa1fa70d3f13b39958ff239078756365b8e850c) |
| P08 [字模点验](../../../glyph-ration--8fd9--p08/) | 实用软件 | BDF 字模的逐像素文案校样与前后差异 | 64×32 屏上新亮 102 点、熄灭 76 点，消除两处缺字及 82 个裁切像素；校样损坏后会拒绝导出。 [实物或测量](../../../glyph-ration--8fd9--p08/evidence/v3-diff.txt) | 已交付 · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/be7df021df45b5f77063b5b0bd2016ca8260b4bd) |
| P09 [钟楼谱局](../../../tower-method--8fd9--p09/) | 创作工具 | 换钟记号编译、验重和个人走位练习 | 课堂乐段 37 行、222 对音符。第 10、22、34 行提示喊令，实际换位在两行后生效。可直接听第 6 号钟。 [实物或测量](../../../tower-method--8fd9--p09/examples/classroom/practice.mp3) | 已交付 · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/61581dc602b37be2c5505bafdd44c39c51a0c220) |
| P10 [断层对弈](../../../faultline-duel--8fd9--p10/) | 完整游戏 | 受固结带约束的岩芯切割对弈 | 可玩完整对局，终局解释首次失机和每种反制。独立胜负搜索核对 384 盘、2,137 种应对。 [实物或测量](../../../faultline-duel--8fd9--p10/evidence/v3-desktop-strategy.png) | 已交付 · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/f0c2c7ed9b38940e86dc408c99bce3fd5c645839) |
| P11 [窗后城](../../../night-facades--8fd9--p11/) | 艺术与交互 | 同一户人家的四时街景、手记与木刻版画 | 一至四联预览与导出均保持 1240∶440 的单幅比例。新浏览器导入独户版画后可恢复住户、四则故事和时刻。 [实物或测量](../../../night-facades--8fd9--p11/evidence/v3/household.svg) | 已交付 · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/8a83841dd152a8f064e3804ff900eecf4796584b) |
| P12 [轨迹校对台](../../../trail-likelihood--8fd9--p12/) | AI 工作流 | 从标注轨迹训练道路匹配器并复核低分差点 | 六条未见路线、每档 1,286 点。5 米独立噪声下为 90.51%，最近边为 80.72%；10 米持续漂移下降至 64.23%。 [实物或测量](../../../trail-likelihood--8fd9--p12/evidence/v3/synthetic-summary.json) | 已交付 · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/b0308ff51ce00d01dc27a8b1264845fce29dd679) |
| P13 [变迁可达簿](../../../token-reach--8fd9--p13/) | 基础系统 | 有界 Petri 网的最短见证和死锁区域 | 能找出四步合法绕行的两步替代路线。独立枚举全部 512 个三状态有向图，核对 4,096 个区域分类和非空循环见证。 [实物或测量](../../../token-reach--8fd9--p13/evidence/sorter-basin.json) | 已交付 · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/e39616d2b4327d47c879c55eba9f01e71fad7d70) |
| P14 [后缀书架](../../../bwt-shelf--8fd9--p14/) | 基础系统 | 可脱离源文件重开的 FM 索引及批量定位 | 同一机器检索同一语料的 18 条请求，逐次冷启中位约 0.654 秒，一次载入批量处理约 0.033 秒。 [实物或测量](../../../bwt-shelf--8fd9--p14/evidence/batch-process.json) | 已交付 · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/5aa88cb4a0ee777a8efca7a074080a17a7d6e8a8) |
| P15 [水阶庭园](../../../lockgarden--8fd9--p15/) | 完整游戏 | 有向闸门均衡、水量守恒与分岔推演 | 核对 773 个局面的 2,704 个合法分岔。实玩闯过八庭，终庭两种起手的最短路线分别为 12 与 16 步。 [实物或测量](../../../lockgarden--8fd9--p15/evidence/v3-branch-desktop.png) | 已交付 · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/3fb006376ac2ad845d107a80455a1209c716be9f) |
| P16 [双目刻片](../../../stereofold--8fd9--p16/) | 创作工具 | 随机点立体图制版、遮挡与盲估视差 | 《海月》31,200 个内区采样位有 25,172 个获得估计，其中 25,162 个误差在 1 像素内；保留置信图与第二张三层校准纸样。 [实物或测量](../../../stereofold--8fd9--p16/examples/pelagic-bell/sheet.pdf) | 已交付 · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/39313107e3f151e5b2906d51043923eda4582f4a) |

## 研究证据与适用范围

![用四项研究首轮原始数据重绘的结果](study-plate.png)

四张图依次比较末号估计覆盖、小基数修正、单路电阻近似和重复根漏检。可运行本目录的 `python plot_studies.py` 从归档表重绘。P02 保留了一个被反驳的假设；P03 区分原本开路、删边断开和有限增量；P04 压力用例按实例合计 38 条根记录，跨实例去重为 15 个坐标。运行前拟定的补充实验设计与结果首度同次提交，先后时间依据作者记录；数值和结论由独立评审重算。[研究评审与反例](reviews/)

P12 的 98 个公开车辆观测采用参考接收机派生的路段标签，两种模型和最近边均为 98/98。该实测无法估计真实步道误配率。P06 的真实阅读器检查通过 Mirador 4.3.0；3.4.3 在同一环境下未通过绘制。P08 的显示、P09 的练习音频及 P16 的印样分别验证到像素、解码和纸面几何层。实体屏、钟队演练、实物打印和人眼融合均未试验。三个浏览器作品的移动端采用 Chromium 模拟触屏。[车辆实验](../../../trail-likelihood--8fd9--p12/evidence/v3/public-transfer.json) · [阅读器实测](../../../canvas-folio--8fd9--p06/EVIDENCE.md) · [印样复验](reviews/P16/formats_review.md)

## 组织、复现与远端记录

一个主智能体串行管理批次提交、共同登记及公共索引整合。实际分派 16 名不同项目负责人，在最多 7 个同时活跃名额内分波开发和评审。6 名独立评审者合计承担 24 份项目评审，其中 4 项研究各 3 份，其余 12 项各 1 份。原评审者在修改后重跑对应反例和新工作流。审查中发现的定位精度问题还触发了 P07 的 V3.1。选题阶段在读取其他六批 96 条记录后替换了冲突方向，最终获得连续登记号 97–112。[选题及备选](selection.md)

主验证环境为 Linux x86-64、CPython 3.12.14、Node 24.22.3 与 Chromium 156。独立验收从各自的受审提交建立临时工作副本，运行 29 条命令，包括 175 项 Python 单元测试以及独立校验、策略树和桌面/触屏浏览器流程。读者核对另外实际执行了 13 个 CLI 目录入口，并通过回环 HTTP 读取了 3 个网页入口。每个项目的参照、数据许可与依赖见项目文档。9 个项目的原创代码未另定开源许可证。[逐项命令与退出码](verification.json) · [各作品入口](gallery.md)

在完整 Git 克隆中从仓库根运行以下命令。浏览器测试需要 Python Playwright、系统 Chromium 及本地回环端口，GIS 比对需要 GDAL，钟谱交叉解码使用 JDK，符号证书复核需要 SymPy；各项目 README 给出其余依赖。程序在临时目录内重跑可写测试。

```sh
python -B _lab/batches/20261202-8fd9f3ac07/verify_projects.py
python -B _lab/batches/20261202-8fd9f3ac07/check_release.py --release
git fetch origin main lab/coordination lab/20261202-8fd9f3ac07
python -B _lab/batches/20261202-8fd9f3ac07/verify_remote.py --expected origin/lab/20261202-8fd9f3ac07 --claim-status completed
python -B _lab/catalog/build.py --check
```

全部受审代码与签署记录已包含在 [默认分支保存提交](https://github.com/juglanshutao-sudo/codex-random/commit/812d2421bdaee8dad481f348e792b280bac903c9)。该快照逐项对照了 16 棵项目树、496 个项目文件以及 103 个去重的证据、演示、需求和说明入口。批次目录与评审也比较了整棵文件树。共同登记中的 16 个状态已逐项写回；每个项目的元数据记录固定的受审代码版本，便于在其他批次继续合入后复查。[远端回读凭据](reviewed-main.json) · [完成登记](https://github.com/juglanshutao-sudo/codex-random/tree/4fd896cb62152d7afb46e6c42b1410a2b1921291/registry/20261202-8fd9f3ac07) · [批次分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261202-8fd9f3ac07)
