# 20261202-e4635f3d · 十六项实验室作品

本批共 16/16 项通过独立复验，其中探索 4/4 项、需求驱动 4/4 项。按说明书 v4.1 第 0.1 节执行。16 个槽位分别由 16 位项目负责人开发。4 项科研实验有三项独立评审职责，4 项实用软件有可核实的需求出处。其余作品以游玩、表达和系统能力立项。

[批次展厅](index.html) · [远端保存回执](delivery.json)。在完整检出的仓库根目录运行 `python3 -m http.server 3000 --bind 127.0.0.1` 后，打开 `http://127.0.0.1:3000/_lab/batches/20261202-e4635f3d/` 可直接播放和操作。下表也可直接在 GitHub 浏览。

展厅在 Chromium 的 1280 × 900 与 390 × 844 视口均已实测。四个分类可跳转，16 个演示可读取，交互电影可以从列表进入。运行画面见[桌面截图](exhibition/desktop.webp)与[手机宽度截图](exhibition/mobile.webp)。

## 从一件作品开始

- 想看一部可以改演的作品，选 P09。先看原版，再定格改针、移动灯光并重放。
- 想看真实仪器数据，选 P07。先用随附的观测片段跑通，再按来源记录获取 185.69 秒完整观测。
- 想复现一个反例，选 P04。相差约两米的端点可以让初始方位翻转近 180°，同时可用高精度积分核对两条分支。

以下命令检出本批 16 个项目、展厅和公共索引。可在本机直接游玩、放映或查阅报告。

```sh
git clone --filter=blob:none --sparse https://github.com/juglanshutao-sudo/codex-random.git
cd codex-random
git sparse-checkout set --no-cone '/_lab/batches/20261202-e4635f3d/' '/_lab/catalog/' '/*--e4635f3d--p*/'
python3 -m http.server 3000 --bind 127.0.0.1
```

打开 `http://127.0.0.1:3000/_lab/batches/20261202-e4635f3d/`。科学、命令行和打印作品的依赖与离线入口见各自 README。

## 作品、证据与运行

| 槽位 | 作品和源码 | 类别 | 完成状态 | 实际达到的能力 | 演示与评审 |
|---|---|---|---|---|---|
| P01 | [前沿到来之前：延迟信号的拉普拉斯反演](../../../causal-contour--e4635f3d--p01/) | F | V3 · 已通过独立复验 | 用延迟信号的闭式真值分离反演轮廓失效与精度不足，逐点误差可从保存的数值回算。 | [演示](../../../causal-contour--e4635f3d--p01/example/contours.png) · [独立复验](reviews/P01-acceptance.md) |
| P02 | [临界簇的代价](../../../cluster-cost--e4635f3d--p02/) | F | V3 · 已通过独立复验 | 按邻边槽位计费，比较临界伊辛格两种采样器的独立样本成本，附精确小格及独立长链。 | [演示](../../../cluster-cost--e4635f3d--p02/evidence/critical-sensitivity.png) · [独立复验](reviews/P02-acceptance.md) |
| P03 | [条纹也会通过分辨率检验吗](../../../split-ring--e4635f3d--p03/) | F | V3 · 已通过独立复验 | 用已知光学截止的合成标靶，测出固定条纹的伪相关如何随曝光复位相位变化。 | [演示](../../../split-ring--e4635f3d--p03/evidence/phase/phase-figure.png) · [独立复验](reviews/P03-acceptance.md) |
| P04 | [对跖线两侧的初始方位](../../../antipode-bearing--e4635f3d--p04/) | F | V3 · 已通过独立复验 | 重建近对跖端点造成约 178° 方位翻转的双支证据，并用短基线反例限定一阶预测。 | [演示](../../../antipode-bearing--e4635f3d--p04/demo/short/short-baselines.png) · [独立复验](reviews/P04-acceptance.md) |
| P05 | [整卷同底 · Roll Base](../../../roll-base--e4635f3d--p05/) | C | V3 · 已通过独立复验 | 从两处片基锁定整卷参考，定位异常通道，以逐帧试调和可重开配方交付 RGB16 正片。 | [演示](../../../roll-base--e4635f3d--p05/evidence/field-trial/comparison.jpg) · [独立复验](reviews/P05-acceptance.md) |
| P06 | [纸条断点 · Strip Break](../../../strip-break--e4635f3d--p06/) | C | V3 · 已通过独立复验 | 保留每条纸张拉伸曲线，区分峰值与断裂，逐条登记复位、零力、重测及方向统计。 | [演示](../../../strip-break--e4635f3d--p06/evidence/mixed-desktop.png) · [独立复验](reviews/P06-acceptance.md) |
| P07 | [脉冲归相 · Pulse Fold](../../../pulse-fold--e4635f3d--p07/) | C | V3 · 已通过独立复验 | 对 CAMRAS 真实记录做延迟校正、折叠与归档比对，分别显示时半和子带间的脉冲重复性。 | [演示](../../../pulse-fold--e4635f3d--p07/evidence/full/band-agreement.png) · [独立复验](reviews/P07-acceptance.md) |
| P08 | [折弯试片账 · Coupon Fold](../../../coupon-fold--e4635f3d--p08/) | C | V3 · 已通过独立复验 | 用重复试片反算特定工况的折弯扣除，校验多折截面内面和展开尺寸，并导出可复核的下料包。 | [演示](../../../coupon-fold--e4635f3d--p08/evidence/offset/sheet.html) · [独立复验](reviews/P08-acceptance.md) |
| P09 | [最后一班渡船 · 侧光针幕](../../../pinlight-ferry--e4635f3d--p09/) | A | V3 · 已通过独立复验 | 播放三幕针幕电影，定格刻针、改灯、精确定位编辑点，并从头重放一份可保存的改演工程。 | [演示](../../../pinlight-ferry--e4635f3d--p09/evidence/last-ferry.mp4) · [独立复验](reviews/P09-acceptance.md) |
| P10 | [末班验票室](../../../last-punch-office--e4635f3d--p10/) | B | V3 · 已通过独立复验 | 在六班末班车上用单孔对照试验筛选判票规程，签发后以乘客来票检验假说并复盘反例。 | [演示](../../../last-punch-office--e4635f3d--p10/evidence/desktop.png) · [独立复验](reviews/P10-acceptance.md) |
| P11 | [轴上的黎明 · 三孔圈声诗](../../../ferry-siren--e4635f3d--p11/) | A | V3.1 · 已通过独立复验 | 三条共轴孔环按同一转速谱发声，留下三章连续声诗、总谱、可改演分轨及整轨录音。 | [演示](../../../ferry-siren--e4635f3d--p11/performance/dawn.wav) · [独立复验](reviews/P11-acceptance.md) |
| P12 | [半张月台 · 抽片纸芝居](../../../folding-wharf--e4635f3d--p12/) | A | V4 · 已通过独立复验 | 一套可按顺序抽演的 A4 纸芝居。半抽停点依次显露线索，表演者循背稿演完六幕，再将卡堆复位。 | [演示](../../../folding-wharf--e4635f3d--p12/edition/half-platform.pdf) · [独立复验](reviews/P12-acceptance.md) |
| P13 | [雾中插景 · Depth Seams](../../../depth-seams--e4635f3d--p13/) | G | V3 · 已通过独立复验 | 在深像素的体积区间中插层、移动与遮挡，可追踪像素的贡献并重开合成。 | [演示](../../../depth-seams--e4635f3d--p13/evidence/fence-crossing.png) · [独立复验](reviews/P13-acceptance.md) |
| P14 | [折返行 · Bidi Run Sheet](../../../bidi-run-sheet--e4635f3d--p14/) | G | V3 · 已通过独立复验 | 检查双向文本在既定换行处的视觉次序、逻辑位置与段级/行级差异，并核验存档与独立实现。 | [演示](../../../bidi-run-sheet--e4635f3d--p14/evidence/after.txt) · [独立复验](reviews/P14-acceptance.md) |
| P15 | [档案连径 · Relation Walks](../../../relation-walks--e4635f3d--p15/) | G | V3 · 已通过独立复验 | 对来源图运行双向正则路径查询。即使端点名单不变，两版证书也能指出哪些最短见证引用了改正过出处的边。 | [演示](../../../relation-walks--e4635f3d--p15/evidence/source-correction.txt) · [独立复验](reviews/P15-acceptance.md) |
| P16 | [扇区声路 · Speaker Sectors](../../../speaker-sectors--e4635f3d--p16/) | G | V3 · 已通过独立复验 | 把移动声源渲染到不等距水平箱阵列，标明覆盖缺口；逐箱点名音和独立轨迹核验用于定位接线与渲染误差。 | [演示](../../../speaker-sectors--e4635f3d--p16/demo/route.png) · [独立复验](reviews/P16-acceptance.md) |

类别 A 为视觉与交互作品，B 为游戏，C 为实用软件，F 为工程科研，G 为基础系统。

| 槽位 | 在项目目录执行 | 检查的代码版本 | 测量边界 |
|---|---|---|---|
| P01 | `python check.py example` | [8ae39c709d](https://github.com/juglanshutao-sudo/codex-random/commit/8ae39c709dcd681615b0f52f3f6388aad7f0b200) | 十倍判定只适用于登记的训练与留出域。解析去时移需要已知延迟及未移位变换。 |
| P02 | `python budget.py --size 24 --temperature tc --observable abs_m --budget 1000000` | [8ae39c709d](https://github.com/juglanshutao-sudo/codex-random/commit/8ae39c709dcd681615b0f52f3f6388aad7f0b200) | 64.63 倍对应 L=24 临界点、绝对磁化与指定分块，95% 区间为 52.23–79.98。 |
| P03 | `python split_ring.py examples/quick.json quick-run` | [8ae39c709d](https://github.com/juglanshutao-sudo/codex-random/commit/8ae39c709dcd681615b0f52f3f6388aad7f0b200) | 仿真模型中的条纹环会越阈。默认网格的首次下穿位置仍接近真实截止。 |
| P04 | `python bearing.py study --out new-study` | [8ae39c709d](https://github.com/juglanshutao-sudo/codex-random/commit/8ae39c709dcd681615b0f52f3f6388aad7f0b200) | 原规则在新增 27 格中失败 17 格，后验筛选通过 9 格，未获得普遍误差保证。 |
| P05 | `python rollbase.py trial examples/field.json 01 new-trial` | [26a2456f76](https://github.com/juglanshutao-sudo/codex-random/commit/26a2456f76a60113415d645fff4a5237a22bb2b0) | 公开实拍只有一帧，跨帧隔离用控制样本验证；没有实拍整卷的绝对色准测量。 |
| P06 | `python tools/demo.py new-demo` | [ad929225cc](https://github.com/juglanshutao-sudo/codex-random/commit/ad929225ccf95530e5fcae984234409918e73001) | 公开纸板数据来自论文图线读数，原始夹距、峰力与断裂应变不能据此恢复。 |
| P07 | `python demo.py --out run-excerpt` | [26a2456f76](https://github.com/juglanshutao-sudo/codex-random/commit/26a2456f76a60113415d645fff4a5237a22bb2b0) | 最高两个子带的轮廓相关较弱，数据不能单独确定物理成因。 |
| P08 | `python fold.py inspect examples/config.json examples/coupons.csv` | [ad929225cc](https://github.com/juglanshutao-sudo/codex-random/commit/ad929225ccf95530e5fcae984234409918e73001) | 软件几何与工况检查经过复算，实际折弯回弹、机床定位和制造精度未经本批实物试验。 |
| P09 | `python3 -m http.server 3000 --bind 127.0.0.1` | [26a2456f76](https://github.com/juglanshutao-sudo/codex-random/commit/26a2456f76a60113415d645fff4a5237a22bb2b0) | 浏览器和数字影片经实测；真实针幕机械的光学响应未经测量。 |
| P10 | `python3 -m http.server 3000 --bind 127.0.0.1` | [26a2456f76](https://github.com/juglanshutao-sudo/codex-random/commit/26a2456f76a60113415d645fff4a5237a22bb2b0) | 验证覆盖内置规则词汇和六章有限状态空间；没有真人玩家的难度或留存测量。 |
| P11 | `python siren.py score.json --out replay` | [83464a302e](https://github.com/juglanshutao-sudo/codex-random/commit/83464a302e0521fe2b5c5f99454b15aacd92bfb8) | 已检测数字播放、频谱与逐样本重混，实物气动孔盘和真人试听未验证。 |
| P12 | `python src/rehearse.py` | [9d281ebc04](https://github.com/juglanshutao-sudo/codex-random/commit/9d281ebc04becc0e208c4d00dd7486e4f9d640fe) | 数字排演校验装台、抽距与错序恢复。复看者认出失物柜、取伞与共伞，具体交接过程仍需推断。实体试印和真人计时未验证。 |
| P13 | `python depth_seams.py trace examples/one-ray.deep.json 0 0` | [26a2456f76](https://github.com/juglanshutao-sudo/codex-random/commit/26a2456f76a60113415d645fff4a5237a22bb2b0) | 本项目的版本化交换格式与实心前景遮罩经过验证，完整 OpenEXR 互操作不在范围内。 |
| P14 | `python sheet.py replay examples/after.json --pick utf16:18` | [ad929225cc](https://github.com/juglanshutao-sudo/codex-random/commit/ad929225ccf95530e5fcae984234409918e73001) | 绑定 Unicode 16.0、FriBidi 与指定 ICU 对照，覆盖双向布局；字形塑形和字体渲染另由排版系统完成。 |
| P15 | `python walks.py replay examples/catalogue.json evidence/after-result.json --audit --sources` | [9d281ebc04](https://github.com/juglanshutao-sudo/codex-random/commit/9d281ebc04becc0e208c4d00dd7486e4f9d640fe) | 有限内存图演示；最短按边数计，同长见证由已记录的排序规则决定。 |
| P16 | `python vbap.py inspect examples/boxes.csv` | [9d281ebc04](https://github.com/juglanshutao-sudo/codex-random/commit/9d281ebc04becc0e208c4d00dd7486e4f9d640fe) | 多声道 PCM 和路由均可独立解码；现场箱位、房间声学与主观声像定位未经实物监听。 |

## 登记、团队与运行环境

批次主写者为 /root。实际并发上限为主智能体加六个子智能体，16 名项目负责人使用独立上下文、分波工作。选题专项按科研、实用、创作与系统四组筛查，设计专项实读 Codex Designer 的 [8485e3b](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3)。探索组的三名独立评审分别核对文献、方法和复现。普通项目按类型分配功能与视觉评审，项目作者另行修复。每项表格中的评审入口列出实际角色、初审、修复与复验。

首次读取说明书的默认分支提交为 1ae619a2ca54，根文件 Git blob 为 dcbebc77acdb76aee25c3ddecd55c4c16fb619ad。最初索引含 1183 条记录。并发增长时从共同分支快进重读，重新比对并重新分配序号。首笔 14 项见 [7b1f748](https://github.com/juglanshutao-sudo/codex-random/commit/7b1f7482411f9314e35edc10d0f2539105eff683)，第二笔见 [8e61905](https://github.com/juglanshutao-sudo/codex-random/commit/8e6190552ca6b81757ea01f4a4b7b7e685c557f8)。原 P06 烘焙事件经独立审查确认与在先登记 1441 重叠，纸张试条以序号 1870 替代 1840，旧事件与理由保留在 [8d1b018](https://github.com/juglanshutao-sudo/codex-random/commit/8d1b0189808ff611d8c3513a3f074df1495be1c1)。孔盘早于后来同机制登记，以 1654 对 1737 为据。参见[候选与出处](candidates.json)、[查重快照](dedup.json)及[选题复核](reviews/P06-selection.md)。

环境为 Linux x86_64、Python 3.12.14、Node 24.22.3、Chromium 156。各项目列出实际依赖与外部样本许可。数字渲染、浏览器播放、数据回算和实物测量的覆盖范围分别列在项目记录。没有公开部署、现场试印或扬声器阵列试听。

## 保存和复验

工作分支为 `batch/20261202-e4635f3d`。各项目的 `project.json` 绑定代码、制品、角色与终验文件。公共[分类索引](../../catalog/README.md)和[机器索引](../../catalog/projects.json)由仓库已有生成器汇总。检出本批完整目录、全局索引及包含所列提交的 Git 历史后，可运行以下检查。

```sh
python3 _lab/batches/20261202-e4635f3d/verify.py --check-code --catalog
```

[工作分支检查点](checkpoint.md) · [共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-e4635f3d)
