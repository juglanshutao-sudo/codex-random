# Cedar · 16 项独立项目

批次 `20261201-cedar9ac7`。共用登记分支从远端接纳的 [9f11beb](https://github.com/juglanshutao-sudo/codex-random/commit/9f11beb9d436e73e77a58911bd070b1983a6f748) 起保留 16 项权属，登记序号 1074–1089。分支 `lab/cedar-9ac7` 保存分阶段代码和证据，普通合并进入 `main`。

主分支已接纳全部 16 项。远端回读核对了 16 个项目的完整 Git 目录树，包括 426 个文件；每个目录在工作分支和主分支的 tree ID 一致。四个探索项目共有 12 份分工独审，其余十二项各有独审，另有两份主智能体专项复验，总计 26 份项目评审记录。开发集成与最终远端核验的版本分别记录，其他团队可以继续推进主分支。[16 项集成提交](https://github.com/juglanshutao-sudo/codex-random/commit/145c0c6ab5336ae5d3f3e366816a0f0ed68bc8ab) · [逐项目远端回执](remote-receipt.json)

## 项目与运行入口

项目介绍可查看启动命令、数据来源及复现步骤。示例栏链接到真实运行产生的证据或可直接下载的作品。

|槽位|项目|类别|可以体验什么|验证|代码版本|
|---|---|---|---|---|---|
|P01|[Rank Bracket · 少赛几场，还能排对名次吗？](../../../projects/rank-bracket--cedar9ac7--p01/README.md)|F|不完整赛程能否恢复潜在排名|120个配对锦标赛，主要增益1.993个百分点，未达到预设的2点门槛 · [示例](../../../projects/rank-bracket--cedar9ac7--p01/evidence/offset.json) · [审查](../../../projects/rank-bracket--cedar9ac7--p01/reviews/)|[0bf250c4](https://github.com/juglanshutao-sudo/codex-random/commit/0bf250c4ca3f6d4fbb2867eace46bd80b978efe6)|
|P02|[Mass Round · 分到整件之后](../../../projects/mass-round--cedar9ac7--p02/README.md)|F|守恒舍入怎样影响一组人的总量|720种排列精确枚举，组方差从11/144到131/144，并构造达到下界的重排 · [示例](../../../projects/mass-round--cedar9ac7--p02/evidence/order-effects.png) · [审查](../../../projects/mass-round--cedar9ac7--p02/reviews/)|[fcb61513](https://github.com/juglanshutao-sudo/codex-random/commit/fcb615133561957b3422d6e15fa1cf173c2e04a5)|
|P03|[Shelf Life Frontier · 一件库存该留给谁？](../../../projects/shelf-life-frontier--cedar9ac7--p03/README.md)|F|过期前该接大单还是留货|800个情景的缺单–报废前沿，独立最大流重核204800个子集 · [示例](../../../projects/shelf-life-frontier--cedar9ac7--p03/evidence/demo-result.json) · [审查](../../../projects/shelf-life-frontier--cedar9ac7--p03/reviews/)|[0bf250c4](https://github.com/juglanshutao-sudo/codex-random/commit/0bf250c4ca3f6d4fbb2867eace46bd80b978efe6)|
|P04|[Inversion Toll · 错序损失账本](../../../projects/inversion-toll--cedar9ac7--p04/README.md)|F|对每对排错顺序的作业计价|从单个估时修正追溯成本；最终7954次单项变化与全部重排吻合 · [示例](../../../projects/inversion-toll--cedar9ac7--p04/evidence/press.json) · [审查](../../../projects/inversion-toll--cedar9ac7--p04/reviews/)|[fcb61513](https://github.com/juglanshutao-sudo/codex-random/commit/fcb615133561957b3422d6e15fa1cf173c2e04a5)|
|P05|[SF Zone Atlas · 音色分区图](../../../projects/sf-zone-atlas--cedar9ac7--p05/README.md)|C|按音键和力度找出真正会发声的采样|1096次真实FluidSynth声部触发对照，含136个系统预置 · [示例](../../../projects/sf-zone-atlas--cedar9ac7--p05/examples/coverage.svg) · [审查](../../../projects/sf-zone-atlas--cedar9ac7--p05/reviews/)|[fcb61513](https://github.com/juglanshutao-sudo/codex-random/commit/fcb615133561957b3422d6e15fa1cf173c2e04a5)|
|P06|[Tar Pax Map · 归档块图](../../../projects/tar-pax-map--cedar9ac7--p06/README.md)|C|从TAR文件字节反查逻辑成员|4936个KiCad归档成员与CPython一致；另测PAX覆盖与GNU扩展 · [示例](../../../projects/tar-pax-map--cedar9ac7--p06/evidence/record-query.txt) · [审查](../../../projects/tar-pax-map--cedar9ac7--p06/reviews/)|[fcb61513](https://github.com/juglanshutao-sudo/codex-random/commit/fcb615133561957b3422d6e15fa1cf173c2e04a5)|
|P07|[MO 槽位追踪器](../../../projects/mo-hash-trail--cedar9ac7--p07/README.md)|C|在实际二进制MO中跟踪查询冲突|在GNU libc和CPython上做1972次查询对照；能报告碰撞与译文物理地址 · [示例](../../../projects/mo-hash-trail--cedar9ac7--p07/evidence/v3-gtk-layout.json) · [审查](../../../projects/mo-hash-trail--cedar9ac7--p07/reviews/)|[3c8e0f70](https://github.com/juglanshutao-sudo/codex-random/commit/3c8e0f706dab203f0c8e2e60119c31d94e4ddab0)|
|P08|[PCX Plane Proof · 从像素查回原文件](../../../projects/pcx-plane-proof--cedar9ac7--p08/README.md)|C|从PCX像素追溯到物理字节及颜色|5个图像共142135像素交叉解码，记录一个黑白解释分歧 · [示例](../../../projects/pcx-plane-proof--cedar9ac7--p08/evidence/hopper.png) · [审查](../../../projects/pcx-plane-proof--cedar9ac7--p08/reviews/)|[3c8e0f70](https://github.com/juglanshutao-sudo/codex-random/commit/3c8e0f706dab203f0c8e2e60119c31d94e4ddab0)|
|P09|[北岸双驿 · Rival Posthouses](../../../projects/rival-posthouses--cedar9ac7--p09/README.md)|B|在六班邮程中同时暗投三条线|70局规则检查；解压后的游戏实玩6班15∶37，手机宽度320–390像素通过 · [示例](../../../projects/rival-posthouses--cedar9ac7--p09/north-coast.zip) · [审查](../../../projects/rival-posthouses--cedar9ac7--p09/reviews/)|[b8df48da](https://github.com/juglanshutao-sudo/codex-random/commit/b8df48da4e10f40a8d30725d6c9b79e1bd08a42f)|
|P10|[上弦以后的房间](../../../projects/quiet-escapement--cedar9ac7--p10/README.md)|A|听一间靠齿、爪、发条驱动的房间|61.245秒四幕立体声、337次机构动作，独立复渲母带一致 · [示例](../../../projects/quiet-escapement--cedar9ac7--p10/album/master.wav) · [审查](../../../projects/quiet-escapement--cedar9ac7--p10/reviews/)|[e0faee6f](https://github.com/juglanshutao-sudo/codex-random/commit/e0faee6f151e71da3e11c19a83dc05830fbefca8)|
|P11|[Stitch Grammar · 棒针织谱校核器](../../../projects/stitch-grammar--cedar9ac7--p11/README.md)|D|追溯每一针从哪几针合并或分出|10组测试；八行针数7→11→7，SVG长标题修复后已重开 · [示例](../../../projects/stitch-grammar--cedar9ac7--p11/examples/alder.svg) · [审查](../../../projects/stitch-grammar--cedar9ac7--p11/reviews/)|[3ed25ed8](https://github.com/juglanshutao-sudo/codex-random/commit/3ed25ed8e889929e44e24170a461a713ce97619c)|
|P12|[叩听 · Tap Timbre](../../../projects/tap-timbre--cedar9ac7--p12/README.md)|E|从实录敲击声训练材质分类器|按21个录音日期留出；2048个已知事件宏平均召回65.10%，690个未知中拒答361个 · [示例](../../../projects/tap-timbre--cedar9ac7--p12/evidence/held-out.png) · [审查](../../../projects/tap-timbre--cedar9ac7--p12/reviews/)|[af9334ca](https://github.com/juglanshutao-sudo/codex-random/commit/af9334ca7972e65879132e8522c47014dc8fbed0)|
|P13|[刻度尺最短性复核](../../../projects/ruler-golomb--cedar9ac7--p13/README.md)|G|给最短不重复刻度尺提供搜索证明|10刻度最短55，独立前缀搜索2821332次，镜像归一后仅1类 · [示例](../../../projects/ruler-golomb--cedar9ac7--p13/evidence/order10-family.json) · [审查](../../../projects/ruler-golomb--cedar9ac7--p13/reviews/)|[ee5495f6](https://github.com/juglanshutao-sudo/codex-random/commit/ee5495f6795b97b22c8436e9c3bb89e572c66f96)|
|P14|[Eclipse Ballot · 最强路径计票](../../../projects/eclipse-ballot--cedar9ac7--p14/README.md)|G|从选票追到多数路径的每个瓶颈|1049组独立对拍；208张Debian公开选票的6个格与官方一致 · [示例](../../../projects/eclipse-ballot--cedar9ac7--p14/evidence/classic45.txt) · [审查](../../../projects/eclipse-ballot--cedar9ac7--p14/reviews/)|[ee5495f6](https://github.com/juglanshutao-sudo/codex-random/commit/ee5495f6795b97b22c8436e9c3bb89e572c66f96)|
|P15|[窑架 · Kiln Shelf](../../../projects/kiln-shelf-cards--cedar9ac7--p15/README.md)|B|旋转翻面陶片让两向符文链同时达标|六关最短步数3、5、9、6、11、14；Chromium实玩与中文离线包回读 · [示例](../../../projects/kiln-shelf-cards--cedar9ac7--p15/downloads/kiln-shelf-offline.zip) · [审查](../../../projects/kiln-shelf-cards--cedar9ac7--p15/reviews/)|[721f15c8](https://github.com/juglanshutao-sudo/codex-random/commit/721f15c8961c710367735f54e5938f4ee9527e4d)|
|P16|[切潮 · Breakwater](../../../projects/facet-sundry--cedar9ac7--p16/README.md)|A|编排切割玻璃棱面和映射色带|3600×4500 RGB 母版与300 ppi A4校样从冻结版本逐字节复现 · [示例](../../../projects/facet-sundry--cedar9ac7--p16/plates/breakwater.png) · [审查](../../../projects/facet-sundry--cedar9ac7--p16/reviews/)|[26c0f91a](https://github.com/juglanshutao-sudo/codex-random/commit/26c0f91a97840c66de0d913441c51185a7b1f67c)|

## 从三件作品开始

先玩《北岸双驿》的一局六班，点开战报试着换派一点脚力。再打开《切潮》的印版，改变光向复渲同一片海浪。想从数据入手，可以打开《叩听》的评估图，再用自带声样试一次预测与反馈。

[北岸双驿 · 实际浏览器画面](../../../projects/rival-posthouses--cedar9ac7--p09/evidence/final-desktop.png)

[叩听 · 已知和未知材质的留出结果](../../../projects/tap-timbre--cedar9ac7--p12/evidence/held-out.png)

[切潮 · 数字制版样张](../../../projects/facet-sundry--cedar9ac7--p16/plates/breakwater.png)


## 计数与复现

16/16 项有可运行成果与独立评审记录。探索 4 项，需求证据保守计入 P05–P08 共 4 项。后续项目即使有需求依据，也不重算此配额。

执行环境为 Linux x86_64、CPython 3.12、Node、Chromium 和 FFmpeg。模型、绘图与声音依赖分别见各项目 README。平台同时开放 7 席，主智能体占一席，另六席用于独立负责人和交叉评审。实际负责人任务为 /root/p01 至 /root/p16。前四项分别由三名非作者承担文献、实现与反例复现，还有额外终版复验；普通项目由不同于作者的代理检查。评审以内容哈希和实际命令绑定版本。

登记时放弃与并行批次重合的候选，没有将这些探查计为交付。各项目的版本证据和限制保存在目录内，合成数据、实录和真实库对照分别注明。

整合评审另见[交付包评审](packaging-review.md)。[干净目录执行回执](acceptance/)保留从指定提交提取项目后重新运行的命令与输出。普通检查通过只证明覆盖的场景；声音经过数字播放器复播，手机尺寸通过 Chromium 触屏仿真，版画未做纸张打样。

统一展示见[实验室作品索引](../../catalog/README.md)。从仓库根运行以下命令核对当前分支中的索引哈希、样本和独审文件。

```sh
python _lab/batches/20261201-cedar9ac7/verify.py HEAD --count 16
```
