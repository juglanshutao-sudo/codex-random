# 批次交付记录

批次 `20261202-d79ca99cb0`，模式 `create_batch`。16 个独立目录均完成 V0 核心试验、V1 可运行作品、针对反馈的修订和 V3 深化。光谱与演奏谱进一步推进到 V4。4 项研究分别经过研究问题、方法实现、复现与反例三种独立审查。4 项实用软件各有公开可查的需求依据。每项的研究或设计记录列出至少三个参照及取舍。总表中的审查链接包含初次发现、冻结版本和复验结果。

[可操作展览](index.html) · [运行命令总表](README.md) · [选题与避重](discovery.md) · [共享登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-d79ca99cb0) · [全仓按类别浏览](https://github.com/juglanshutao-sudo/codex-random/blob/main/_lab/catalog/README.md)

## 开始体验

* 想先玩一局，可打开 **P09 化石层面**，比较探查 D3 前后的第三行横切，观察原本可能断裂的化石如何被证据排除。
* 想看一个无法靠更多拟合解决的问题，可打开 **P03 潮峰之间** 的[成对曲线](../../../tide-crest--d79ca99cb0--p03/paired.html)，逐个检查相同的观测如何对应不同的真实峰数。
* 想听作品，可播放 **P11 会唱歌的围栏** 的[缺齿乐章](../../../fence-echo--d79ca99cb0--p11/listen/02-missing-teeth.mp3)及[同击异位对听](../../../fence-echo--d79ca99cb0--p11/listen/gate-audition/pair.wav)。
* 想动手创作，可在 **P15 滚动的笔** 打开[双色版稿](../../../rolling-quill--d79ca99cb0--p15/examples/reed-bank.quill.json)，移动笔架后导出自己的分色套印包。

在仓库根目录运行 `python -m http.server 3000`，浏览器打开 `http://localhost:3000/_lab/batches/20261202-d79ca99cb0/`。网页应用可从展览直接进入。科学实验、CLI、PDF 和音频工具的依赖和最短运行路径列在各项目 README。完整归档解压后可用相同方式浏览。

| 槽位与源码 | 类别及终验版本 | 已验证的能力或结论 | 已审源码与入口 |
|---|---|---|---|
| P01 · [检查点重放实验台 · WindowTape](../../../window-tape--d79ca99cb0--p01/README.md) | F · V3 | 在 4 个检查点和 4 个窗口槽下，热区节省 39.2%，周期尖峰节省 11.9%。固定总预算后，分配可随负载改变最优解。 | [cb82c496](https://github.com/juglanshutao-sudo/codex-random/commit/cb82c49600e951944046cf9c51414944672af19f) · [审查](../../../window-tape--d79ca99cb0--p01/REVIEW.md) · [展示](../../../window-tape--d79ca99cb0--p01/index.html) |
| P02 · [波数间距与红外谱带面积](../../../band-area--d79ca99cb0--p02/README.md) | F · V4 | 波数等距重采样对边缘峰有益，对重叠峰也可能放大面积误差。V4 经三种平滑参数及微弱扰动复核，保留了公开的胜负结果。 | [b725d03a](https://github.com/juglanshutao-sudo/codex-random/commit/b725d03af589298e81cd3f30316ee006ad3b3f53) · [审查](../../../band-area--d79ca99cb0--p02/REVIEW.md) · [展示](../../../band-area--d79ca99cb0--p02/sensitivity/summary.csv) |
| P03 · [潮峰之间 · Tide Crest Resolution](../../../tide-crest--d79ca99cb0--p03/README.md) | F · V3 | 双分潮法少错判 19.44 个百分点，低于 20 点门槛。另构造两条拥有相同 97 个观测值、真实峰数不同的曲线。 | [926f61fe](https://github.com/juglanshutao-sudo/codex-random/commit/926f61fe4059d7b194e6117829d36f5307f097ed) · [审查](../../../tide-crest--d79ca99cb0--p03/REVIEW.md) · [展示](../../../tide-crest--d79ca99cb0--p03/index.html) |
| P04 · [转过几圈 · Anchored Phase Lifts](../../../anchored-phase--d79ca99cb0--p04/README.md) | F · V3 | 在给定限速、量测带与精确锚点的模型里，给出可行圈数和整轨证书。1,080 组校准设置检验参数错配和锚点布局。 | [ee139dd4](https://github.com/juglanshutao-sudo/codex-random/commit/ee139dd475bee6a7d23e1b44d39e10ec2b49a2fd) · [审查](../../../anchored-phase--d79ca99cb0--p04/REVIEW.md) · [展示](../../../anchored-phase--d79ca99cb0--p04/evidence/sensitivity.csv) |
| P05 · [节期考日 · Paschal Desk](../../../paschal-desk--d79ca99cb0--p05/README.md) | C · V3 | 从真实契据的节期写法算出日期，保存后可按日序回读。核对了 6,085 个历表年，并尝试篡改存档。 | [5c74821c](https://github.com/juglanshutao-sudo/codex-random/commit/5c74821caa3b04f9c5f3bd337788570060b125f4) · [审查](../../../paschal-desk--d79ca99cb0--p05/REVIEW.md) · [展示](../../../paschal-desk--d79ca99cb0--p05/index.html) |
| P06 · [工时折页 · Clock Fold](../../../clock-fold--d79ca99cb0--p06/README.md) | C · V3 | 对跨夏令时的 Org CLOCK 记录逐端点消歧，保留源行及选择。验证了时钟回拨、重叠区段和旧证据失效。 | [5b85282d](https://github.com/juglanshutao-sudo/codex-random/commit/5b85282de57d32145fd4a1fa0202e6745be1af12) · [审查](../../../clock-fold--d79ca99cb0--p06/REVIEW.md) · [展示](../../../clock-fold--d79ca99cb0--p06/examples/night-desk.txt) |
| P07 · [水文分栏 · Gage Columns](../../../gage-columns--d79ca99cb0--p07/README.md) | C · V3 | 读入并逐字节恢复 USGS RDB 水文表。比较前后归档时分清站点、记录器、时区、数值及质量限定符，保留歧义候选。 | [c2dcac7c](https://github.com/juglanshutao-sudo/codex-random/commit/c2dcac7c310a914c64c9bc64015d61305e5d6269) · [审查](../../../gage-columns--d79ca99cb0--p07/REVIEW.md) · [展示](../../../gage-columns--d79ca99cb0--p07/evidence/v3-comparison.csv) |
| P08 · [孔径蒙版 · Aperture Stencil](../../../aperture-stencil--d79ca99cb0--p08/README.md) | C · V3 | 将图像坐标区域编成 FITS，导出新增和移除的像素。样例共用 86 点、新增 15、移除 7，另用 CFITSIO 读回核对。 | [3b9a4ca8](https://github.com/juglanshutao-sudo/codex-random/commit/3b9a4ca874d09fd053623623ce0f02743089828c) · [审查](../../../aperture-stencil--d79ca99cb0--p08/REVIEW.md) · [展示](../../../aperture-stencil--d79ca99cb0--p08/examples/difference/comparison.json) |
| P09 · [化石层面 · Bedding Plane](../../../bedding-plane--d79ca99cb0--p09/README.md) | B · V3 | 在已探明格子上推演切线的最佳和最坏结果。核对 1,135 条实际切线，示例通过探查 D3 把 4,004 种布局收窄到 4 种。 | [f7ce7fa6](https://github.com/juglanshutao-sudo/codex-random/commit/f7ce7fa68c27d5f13dac16e0b258f14dfe690a34) · [审查](../../../bedding-plane--d79ca99cb0--p09/REVIEW.md) · [展示](../../../bedding-plane--d79ca99cb0--p09/index.html) |
| P10 · [交错时针 · Crossing Hands](../../../crossing-hands--d79ca99cb0--p10/README.md) | B · V3 | 双转盘送件解谜能逐次检查同一张卡内的换手，倒退查看货主，再从卡端改排指令。遍历 3,017 份方案和 20,995 帧。 | [4e50eb16](https://github.com/juglanshutao-sudo/codex-random/commit/4e50eb167fa1aed6a8a644d1699cc73695be6700) · [审查](../../../crossing-hands--d79ca99cb0--p10/REVIEW.md) · [展示](../../../crossing-hands--d79ca99cb0--p10/index.html) |
| P11 · [会唱歌的围栏 · The Singing Fence](../../../fence-echo--d79ca99cb0--p11/README.md) | A · V4 | 三乐章 79 秒，散射点位置和两人走位决定双耳回声。可将同一击移到另一地点对听，也可把密集走位、跨页长提示印成可跟奏的谱。 | [e819b588](https://github.com/juglanshutao-sudo/codex-random/commit/e819b588cb7baa65e1e79bded1a4fe5484c07cfe) · [审查](../../../fence-echo--d79ca99cb0--p11/REVIEW.md) · [展示](../../../fence-echo--d79ca99cb0--p11/listen/01-comb.mp3) |
| P12 · [纸上日蚀 · Paper Eclipse](../../../paper-eclipse--d79ca99cb0--p12/README.md) | D · V3 | 用前后帧套描编辑纸盘动画，输出开槽盘和镜中样片。6–16 格逐帧核对，覆盖 121 张浏览器画面及 121 张 PDF 取样。 | [24cf5d3a](https://github.com/juglanshutao-sudo/codex-random/commit/24cf5d3a40adf969ce6f2781db6c7f9f7c383c95) · [审查](../../../paper-eclipse--d79ca99cb0--p12/REVIEW.md) · [展示](../../../paper-eclipse--d79ca99cb0--p12/index.html) |
| P13 · [分叉与合流 · Fork Normal](../../../fork-normal--d79ca99cb0--p13/README.md) | G · V3 | 对有限重写规则输出可重放证书。不相交闭集可以证明两侧都会循环的分叉仍不能汇合，预算耗尽保留未知。 | [fafdfbea](https://github.com/juglanshutao-sudo/codex-random/commit/fafdfbea4fee28d3ae28b10e3b8efae6db457e13) · [审查](../../../fork-normal--d79ca99cb0--p13/REVIEW.md) · [展示](../../../fork-normal--d79ca99cb0--p13/evidence/closed-cycles-proof.json) |
| P14 · [区间法庭 · Interval Court](../../../interval-court--d79ca99cb0--p14/README.md) | G · V3 | 对时序关系生成独立可验的矛盾树和冲突行集。七行审计例缩成三行，35 与 36 个节点分开了待定和逐行不可删。 | [ad50f4fa](https://github.com/juglanshutao-sudo/codex-random/commit/ad50f4fa9be0f05c160c7ce85a3df3842a2419e3) · [审查](../../../interval-court--d79ca99cb0--p14/REVIEW.md) · [展示](../../../interval-court--d79ca99cb0--p14/evidence/v3-core.json) |
| P15 · [滚动的笔 · Rolling Quill](../../../rolling-quill--d79ca99cb0--p15/README.md) | D · V3 | 以凸多边形的逐顶点滚动生成可分笔的圆弧长卷，净稿与导出 SVG 共用画幅和笔宽。同色笔可合版，套印 ZIP 含可对位的单色 SVG、叠印总样和清单。 | [624af27b](https://github.com/juglanshutao-sudo/codex-random/commit/624af27bb32bc08cfeb719116c96f3b8cb11091d) · [审查](../../../rolling-quill--d79ca99cb0--p15/REVIEW.md) · [展示](../../../rolling-quill--d79ca99cb0--p15/index.html) |
| P16 · [末行来信 · Last Words](../../../last-words--d79ca99cb0--p16/README.md) | D · V3 | 给原文每个末词写一个新的诗行，得到整诗和竖读两种作品。可重新安放重复末词上的句首、预览交换、找回未匹配行，再导出双语印本。 | [8c6801e4](https://github.com/juglanshutao-sudo/codex-random/commit/8c6801e4fe5e89235cabdcd2153ec7ec93df083d) · [审查](../../../last-words--d79ca99cb0--p16/REVIEW.md) · [展示](../../../last-words--d79ca99cb0--p16/index.html) |

## 需求与探索

4 项需求项目中，P05 用诺丁汉大学特藏契据已释读的节期日期，P06 用 Org 用户关于工时重叠和未关闭记录的公开问题，P07 用 USGS 原始 RDB 样本和水文软件已有的读表工作流，P08 用 CIAO 科学分析教程中的源区、遮挡与背景区。资料性质各异，本批未开展用户访谈。创作工具的操作需求另见对应设计记录。[P05 史料](../../../paschal-desk--d79ca99cb0--p05/README.md) · [P06 用户问题](../../../clock-fold--d79ca99cb0--p06/README.md) · [P07 样本出处](../../../gage-columns--d79ca99cb0--p07/examples/SOURCES.md) · [P08 天文工作流](../../../aperture-stencil--d79ca99cb0--p08/docs/design.md)

* P01 的联合节省门槛被反例推翻。实际计数以注册的标量运算为单位，GPU 显存、带宽与实机耗时尚未测量。
* P02 的等波数重采样假设仅部分获得支持。真实仪器、其他背景漂移和原生非均匀坐标惩罚的对比尚未验证。
* P03 注册的联合假设被反驳。受测网格以外，增水模型的临界近重根可能落进同一个 0.25 分钟扫描区间。研究未使用实际验潮站数据。
* P04 的可辨识和歧义结论在所述限速与精确锚点范围内得到支持。物理编码器和带误差的锚点仍待实测。

## 团队、证据与复验

本批一名主智能体负责登记、集成和远端核对，16 名独立指定的项目负责人以 P01–P16 对应各目录。执行环境最多同时容纳主智能体和六名子智能体，研发与评审分波进行。主智能体也提交了部分修复，这些修复由其他评审复验。研究评审分别为 `science_methods`、`science_code`、`science_repro`。普通项目由 `visual_first`、`arts_review`、`design` 分组评审。P01 另有独立界面复验。报告将作者测量、独立操作及数字反例分开保留。[初审](reviews/v1/) · [终验](reviews/final/) · [独立探针](reviews/probes/)

代码运行于 Linux x86-64、Python 3.12、Node 24 和 Chromium 156。项目按需使用 NumPy、SciPy、Matplotlib、Playwright、Inkscape、Poppler、FFmpeg 或 CFITSIO。P11 的播放器信号经过 SDL 文件音频设备，真人耳听尚未进行。P12 的镜面验证由浏览器和实际 PDF 的栅格取样完成；实体纸盘及 P15 绘图仪套色均未实测。手机尺寸和触控均用浏览器模拟。代码、原创图文及声音与外部依赖的来源和适用许可分别见各项目的研究记录，USGS 样本保留原有来源说明。

共同登记先在 `lab/coordination` 完成，再推进独立工作分支 `batch/20261202-d79ca99cb0`。登记序号为 1240–1255。产品树的冻结 SHA 列于表中；整合使用远端最新主分支和现有总索引生成器。默认分支合入和登记关闭的实际 SHA 由交付回执关联，避免文件引用自身提交。[登记事务](https://github.com/juglanshutao-sudo/codex-random/commit/d0028e907100e97f7d1fdf8cae7a4accfa9d091e) · [批次工作分支](https://github.com/juglanshutao-sudo/codex-random/tree/batch/20261202-d79ca99cb0)

## 干净包实测

从已审产品和最终展页提交 `64220ae9c46b6d6dfdc0a27f0b2aeab70e40bb67` 的 Git 对象单独打包，在不含其他项目的目录中执行 29 条入口命令。16 张项目卡都通往登记的演示，10 个实际浏览器页面无脚本或请求错误，249 个本地链接与资源均可读取。测试前后提取目录零文件变化。24 个外部来源链接保留在文档中，这次离线检查覆盖的是随包分发内容。从仓库根可运行 `python _lab/batches/20261202-d79ca99cb0/verify_package.py --repo . --ref HEAD --out /tmp/d79-clean-replay`，输出目录需为新目录。[原始摘要](gallery-evidence/clean-package-64220ae.json) · [桌面目录](gallery-evidence/desktop-catalogue.png) · [手机目录](gallery-evidence/mobile-catalogue.png)
