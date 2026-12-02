# 自主研发实验室 · 20261201-7ef6eccb27

**16 项研发验收通过。** 四项探索实验 P01—P04 分别经过三位独立评审。四项需求配额取自 P05—P08，在立项资料中逐项列出实际工作流程、查阅日期和本批的推断。其余项目按创作、系统或体验价值登记，实用和创作工具的需求出处见各自说明。每项有三个已查阅的对照项目或成果。

从[中文展示与运行入口](gallery.md)开始。想玩一局可以先开旋席剧场，想核对真实工作流程可以看配料缺口台，想复现实验可以读方向平均的盲区。此批覆盖 A 至 G 七类，源码、样例、演示和验证材料均可下载到本地使用。

| 槽位 | 项目与源码 | 类别 | 机制 | 实测证据 | 最终状态 |
| --- | --- | --- | --- | --- | --- |
| P01 | [文本锚点实验](../../../anchor-diff--7ef6--p01/README.md) | G | 唯一行锚点与精确间隙补丁 | [69 组后续对比含 2 组实际改稿](../../../anchor-diff--7ef6--p01/evidence/v3.csv) | [V3 通过](../../../anchor-diff--7ef6--p01/reviews/final.md) |
| P02 | [方差的有效位](../../../centered-moments--7ef6--p02/README.md) | F | 以已存浮点数的精确方差为真值 | [288 组 ULP、顺序及分块组合](../../../centered-moments--7ef6--p02/evidence/ulp-sweep.csv) | [V3 通过](../../../centered-moments--7ef6--p02/reviews/final.md) |
| P03 | [方向平均的盲区](../../../compass-resultant--7ef6--p03/README.md) | F | 方向平均与拒报规则 | [48,000 批次区分固定和独立抽样](../../../compass-resultant--7ef6--p03/evidence/v3/membership_summary.csv) | [V3 通过](../../../compass-resultant--7ef6--p03/reviews/final.md) |
| P04 | [夹逼求根账](../../../bracket-ledger--7ef6--p04/README.md) | F | 有求值账单和括区证书的求根 | [135 组配对敏感性实验](../../../bracket-ledger--7ef6--p04/evidence/sensitivity.csv) | [V3 通过](../../../bracket-ledger--7ef6--p04/reviews/final.md) |
| P05 | [请求占时对照](../../../har-occupancy--7ef6--p05/README.md) | C | 从 HAR 分解占用、并发、空闲 | [同一浏览器导航的两套计时对账](../../../har-occupancy--7ef6--p05/evidence/paired.txt) | [V3 通过](../../../har-occupancy--7ef6--p05/reviews/final.md) |
| P06 | [分段面团称量单](../../../mix-ticket--7ef6--p06/README.md) | C | 带秤分度的酵种、主面团及分割单 | [8 g 反例关闭，13 份共 1,218 g](../../../mix-ticket--7ef6--p06/evidence/v3.txt) | [V3 通过](../../../mix-ticket--7ef6--p06/reviews/final.md) |
| P07 | [针数放码簿](../../../gauge-shaper--7ef6--p07/README.md) | C | 花样和合法行共同约束增减针 | [345 次最短扩展、540 次轮廓核查](../../../gauge-shaper--7ef6--p07/evidence/verify.txt) | [V3 通过](../../../gauge-shaper--7ef6--p07/reviews/final.md) |
| P08 | [配料缺口台](../../../kit-shortfall--7ef6--p08/README.md) | C | 替代料最大流、短缺证明和补货 | [576 次补货枚举、36 次 Hall 子集核对](../../../kit-shortfall--7ef6--p08/evidence/v3.txt) | [V3 通过](../../../kit-shortfall--7ef6--p08/reviews/final.md) |
| P09 | [名字织谱](../../../warp-letter--7ef6--p09/README.md) | D | 文字穿综、循环接缝修补和浮长定位 | [11 个浮长见证，5 文件重开一致](../../../warp-letter--7ef6--p09/evidence/v3.json) | [V3 通过](../../../warp-letter--7ef6--p09/reviews/final.md) |
| P10 | [折痕顶点诊断](../../../crease-census--7ef6--p10/README.md) | D | 精确坐标的局部折痕条件和赋值 | [1,458 个局部赋值和 12 个旋转](../../../crease-census--7ef6--p10/evidence/v3-release.txt) | [V3 通过](../../../crease-census--7ef6--p10/reviews/final.md) |
| P11 | [分支文本缓冲区](../../../branch-buffer--7ef6--p11/README.md) | G | 可分支文本、Unicode 坐标和结构共享 | [4,096 次插入从 4,096 片降至 64 片](../../../branch-buffer--7ef6--p11/evidence/measure.txt) | [V3 通过](../../../branch-buffer--7ef6--p11/reviews/final.md) |
| P12 | [近词检索树](../../../metric-lexicon--7ef6--p12/README.md) | G | 可解释的近词检索和零距离直查 | [8,880 次完整或限量查询与穷举核对](../../../metric-lexicon--7ef6--p12/evidence/v3-verify-raw.txt) | [V3 通过](../../../metric-lexicon--7ef6--p12/reviews/final.md) |
| P13 | [旋席剧场](../../../jury-carousel--7ef6--p13/README.md) | B | 有限换座、同时投票和跨幕记忆 | [三幕剧本、424 次后续分支比较](../../../jury-carousel--7ef6--p13/evidence/v3-branches.json) | [V3 通过](../../../jury-carousel--7ef6--p13/reviews/final.md) |
| P14 | [铰链灯笼](../../../hinge-lantern--7ef6--p14/README.md) | A | 从邻接树驱动铰链、预览展平 | [68 个重叠构型共 770 个可行换铰链方案](../../../hinge-lantern--7ef6--p14/evidence/v3/verification.txt) | [V3 通过](../../../hinge-lantern--7ef6--p14/reviews/final.md) |
| P15 | [影幕曲谱](../../../umbra-score--7ef6--p15/README.md) | D | 纸偶和光源的自适应投影动画 | [251 次 Chromium 播放检查，峰值约 0.49248 px](../../../umbra-score--7ef6--p15/evidence/browser-v3.json) | [V3 通过](../../../umbra-score--7ef6--p15/reviews/final.md) |
| P16 | [参考色研习簿](../../../palette-apprentice--7ef6--p16/README.md) | E | 受锁色约束的可训练和可重开色板 | [RGB、Lab 两种拟合与目标图基线比较](../../../palette-apprentice--7ef6--p16/evidence/v3-verify.txt) | [V3 通过](../../../palette-apprentice--7ef6--p16/reviews/final.md) |

## 开发、实验与独立审查

主智能体 `/root` 串行负责登记和 Git。16 个不同的项目负责人 `/root/p01` 至 `/root/p16` 各自实现一个归属明确的项目。宿主共 7 个槽位，含主智能体，实际按波次调度。调研、历史盘点、目录整合与审查另行分工。中断恢复沿用同一批次和同一工作区。方向估计的极端输入、求根回调失败和多项产品边界在 V1 常规测试通过后才由独立评审检出。主智能体参与了四个研究项目的后续实现或整合，最终复验均由独立评审执行。

| 范围 | V1 独立责任 | V2/V3 实际复验代码 |
| --- | --- | --- |
| P01—P04 | `ref_literature`、`ref_method`、`ref_counter` 分别审查依据、方法及反例 | [18465a20](https://github.com/juglanshutao-sudo/codex-random/commit/18465a20d6c38eed9e7b9ea2892bb4acf0b37cb4)，由 `ref_method` 复验 |
| P05—P10 | `practice_review` 复核实用和创作流程 | [a4f284d7](https://github.com/juglanshutao-sudo/codex-random/commit/a4f284d71e04136394bcf2b3414084ae88714700) |
| P11、P12、P15、P16 | `systems_review` 检查系统语义、真实产物和独立输入 | [da354ed0](https://github.com/juglanshutao-sudo/codex-random/commit/da354ed01579e2bb8232731a041492b2af9bb7f3) |
| P13、P14 | `visual_review` 先打开四张截图盲审，再实际操作 | [c80984bf](https://github.com/juglanshutao-sudo/codex-random/commit/c80984bf1ba439701f9f4e634b186be7629beab6) |

合计 24 份首轮项目审查、16 份最终复验，另有 2 份单独存档的视觉盲审观察。真实运行环境为 Linux x86-64、Python 3.12.14、Node.js 24.22.3 和 Chromium 156。每个项目自己的 README 给出依赖、命令、样例和适用范围。测试范围覆盖浏览器桌面与触屏模拟、确定性算法、受控仿真和离线数据。针织和织机作品提供数字工作单与验证，实体试织仍待进行。折痕诊断给出局部必要条件，灯笼的重叠检查针对完全展开的端点。游戏的人体可用性尚无用户研究。

## 登记、复算与保存

历史基线 `36bfbe02` 包含 63 组旧作。通过实际读取历史摘要和同期记录进行语义比对。两次普通推送因其他团队已推进而被拒，重新查重后替换了保序校准、GPX 断点里程、欧氏节奏、回滚动态连通、潮汐鸟群、电量预测等重复机制。登记事务在 256 个已有事件之后分配 257—272，远端回读 16 个条目与本地树一致。[登记提交](https://github.com/juglanshutao-sudo/codex-random/commit/bd102649c354e0754b9416afd87bd02b1f8ecb55) · [候选、备选及来源](discovery.json)

`release.json` 绑定项目身份、复验提交、实际评审与 415 个受审文件的 SHA-256。日后可在仓库根目录执行以下命令。图像和浏览器项目需要先安装各自 README 所列的本地依赖。

```sh
python3 _lab/batches/20261201-7ef6eccb27/verify_release.py
python3 _lab/batches/20261201-7ef6eccb27/verify_release.py --run
python3 _lab/batches/20261201-7ef6eccb27/verify_release.py --slot P03 --run
```

[16 套运行日志](validation/) · [版本和指纹](release.json) · [独立探针复现](review-tools/) · [统一作品索引](../../catalog/README.md) · [本批共同登记与远端保存回执](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-7ef6eccb27)
