# 交付报告 · 20261201-b50fa832

这一批里有两种刚好相反的发现。一次州际人口变动可以精确到改变席位所需的第 20 人；同一组雨量计读数却容得下多段完全不同的降雨过程。两项实验都给出了能独立重算的依据。本批已交付 16/16 项，覆盖七个类别。四项探索研究各有资料、方法和复现三份独立初审，九项实用项目各有可追溯的需求证据。[批次状态与启动入口](README.md)

## 建议从这三项开始

1. **玩一场《替场，开幕》。** 在项目目录运行 `python3 -m http.server 8099 --bind 127.0.0.1`，访问 `http://127.0.0.1:8099/`。先亲自指挥第 01 场的前两拍，再导入第 03 场余汀的提示本，换角重演一次。少了谁、迟到哪一拍，都能在台词里看到后果。[游戏与提示本](../../../projects/orpheum--b50fa832--p09/README.md)
2. **拿人口表验一次《最后一席》。** 从“Run an audit”运行官方数据示例，先读明尼苏达和纽约的席位变化，再用“Verify a radius after the fact”检验所有其他方向。命令行只需 Python 标准库。[人口表、复算命令与证书](../../../projects/last-seat--b50fa832--p08/README.md)
3. **听一遍《瓷时》。** 下载 Opus 或 FLAC 即可播放。若想自己听辨结尾，先听完再打开同步乐谱，对照最后一声如何回应开头。完整 `edition` 目录含音频、谱面与浏览器所需文件。[录音与乐谱](../../../projects/porcelain-hours--b50fa832--p10/README.md)

## 十六个项目及验证材料

项目名通向源码、依赖与启动说明。每行的“证据”固定到产生该材料的源码提交，“复验”通向项目最后一次独立复验，其中记录被测提交、操作与范围。

| 槽位 | 项目 | 类别 | 可以实际体验或复核的结果 | 材料 |
|---|---|---|---|---|
| P01 | [震相校历](../../../projects/epoch-weave--b50fa832--p01/README.md) | 实用软件 | 用地震波形本身的采样钟逐段核对仪器生效期。Albuquerque 两份观测共 2,548 个样本，另用人为制造的空档、重叠和时钟改动检查误判。 | [证据](https://github.com/juglanshutao-sudo/codex-random/blob/74cdc0425f5ed9cb0877caefc4da0ff6a91e7221/projects/epoch-weave--b50fa832--p01/fixtures/SOURCES.md) · [复验](../../../projects/epoch-weave--b50fa832--p01/reviews/final.md) |
| P02 | [逐页勘合](../../../projects/spread-ledger--b50fa832--p02/README.md) | 实用软件 | 从报纸 METS 重排扫描页。1898 年《National Tribune》样本还原 8 个版位、32 个文件引用；遇到两个附件争同一位置时，报告展示两套互斥的完整配对。历史对照表转录自同一份 XML。 | [证据](https://github.com/juglanshutao-sudo/codex-random/blob/a1759b8ef3d357b90805531369ef275361422341/projects/spread-ledger--b50fa832--p02/evidence/mappings-v3.txt) · [复验](../../../projects/spread-ledger--b50fa832--p02/reviews/final.md) |
| P03 | [零号索引](../../../projects/index00--b50fa832--p03/README.md) | 实用软件 | 按 CUE 的 INDEX 00/01 分配曲前间隙。删除原始音频后，三种切分策略均重建了同一段 132,772 帧立体声，仍能定位重新归属的 1,764 帧。 | [证据](https://github.com/juglanshutao-sudo/codex-random/blob/107343ab1468bfb50ee5b07a8f9f17322b4691a2/projects/index00--b50fa832--p03/evidence/v3-real-deliveries.txt) · [复验](../../../projects/index00--b50fa832--p03/reviews/final.md) |
| P04 | [触页分册](../../../projects/emboss-fold--b50fa832--p04/README.md) | 实用软件 | 在纸张上限内重排双面盲文，并核对每张纸上的行和空白。50 页 DAISY 样本分为 10、10、5 张三册，列出 20 张纸变动后的册内位置。 | [证据](https://github.com/juglanshutao-sudo/codex-random/blob/74cdc0425f5ed9cb0877caefc4da0ff6a91e7221/projects/emboss-fold--b50fa832--p04/evidence/v3-interop.txt) · [复验](../../../projects/emboss-fold--b50fa832--p04/reviews/final.md) |
| P05 | [看不见的峰](../../../projects/hidden-peak--b50fa832--p05/README.md) | 工程科研 | 在同一求值上限内比较积分算法。2,000 个预设窄峰样例中，误报收敛从 1,961 例降至 1,709 例，未达到预设的减半目标；另给出已知斜率上限时可核验的积分界。 | [证据](https://github.com/juglanshutao-sudo/codex-random/blob/5063aac6d34e4b4a91d3e99518f662636e14ad9d/projects/hidden-peak--b50fa832--p05/evidence/v3-certificate.txt) · [复验](../../../projects/hidden-peak--b50fa832--p05/reviews/final.md) |
| P06 | [一方物种](../../../projects/quadrat-richness--b50fa832--p06/README.md) | 工程科研 | 用真值已知的模拟群落比较“把样方放远些”和“校正漏计物种”。16,128 次调查里，预设聚集条件下前者额外减少平均绝对误差 18.86 种，95% 区间 18.42–19.28。独立散布和狭长生境出现反转。 | [证据](https://github.com/juglanshutao-sudo/codex-random/blob/5063aac6d34e4b4a91d3e99518f662636e14ad9d/projects/quadrat-richness--b50fa832--p06/evidence/primary.csv) · [复验](../../../projects/quadrat-richness--b50fa832--p06/reviews/final.md) |
| P07 | [雨落何时](../../../projects/rain-interval--b50fa832--p07/README.md) | 工程科研 | 仅凭翻斗时刻、斗容与强度上限，计算每个时间窗的可行雨量。模型内 21,084 个分窗均覆盖真值；复验重建 336 条相容降雨过程。漏翻一斗或时间取整会使覆盖失效。 | [证据](https://github.com/juglanshutao-sudo/codex-random/blob/5063aac6d34e4b4a91d3e99518f662636e14ad9d/projects/rain-interval--b50fa832--p07/results/identification.png) · [复验](../../../projects/rain-interval--b50fa832--p07/reviews/final.md) |
| P08 | [最后一席](../../../projects/last-seat--b50fa832--p08/README.md) | 工程科研 | 在固定总人口下穷核各州之间的最小转移。用 2020 年官方人口表，明尼苏达向纽约转 20 人可改变一席；2,450 个方向上转 19 人均无变化。仅增加纽约人口时需 89 人。 | [证据](https://github.com/juglanshutao-sudo/codex-random/blob/5063aac6d34e4b4a91d3e99518f662636e14ad9d/projects/last-seat--b50fa832--p08/evidence/v3-verify.txt) · [复验](../../../projects/last-seat--b50fa832--p08/reviews/final.md) |
| P09 | [替场，开幕](../../../projects/orpheum--b50fa832--p09/README.md) | 游戏 | 调度替角、场务和道具完成三幕戏。第 03 场的同一本提示交给余汀能准点 18/18 拍、完成 3/3 处揭示；交给黎禾只有 12/18 拍和 1/3 处揭示。可导出提示本亲自重演。 | [证据](https://github.com/juglanshutao-sudo/codex-random/blob/fdb75151ff3b554c781023b29d069237fd3b3ef2/projects/orpheum--b50fa832--p09/evidence/alternate-show.json) · [复验](../../../projects/orpheum--b50fa832--p09/reviews/final.md) |
| P10 | [瓷时](../../../projects/porcelain-hours--b50fa832--p10/README.md) | 交互与艺术 | 六件虚构瓷器以 220 次敲击演奏一首 4 分 04 秒的三乐章作品。交付 Opus、无损 FLAC、可重渲染的乐谱与同步浏览器乐谱。无损还原与重渲染所得 WAV 逐字节一致。 | [证据](https://github.com/juglanshutao-sudo/codex-random/blob/3661efbbc1c7f648eac08dfd9c9628957fdeb022/projects/porcelain-hours--b50fa832--p10/evidence/v3-full-verification.txt) · [复验](../../../projects/porcelain-hours--b50fa832--p10/reviews/final.md) |
| P11 | [留存再访](../../../projects/revisit-carry--b50fa832--p11/README.md) | 实用软件 | 从 WARC 再访记录追到内容原件并导出可携带子集。两组 Heritrix 馆藏分别还原 68,639 和 75,331 字节的正文；独立读取得到相同 HTTP 头与正文，去掉原件即报错。 | [证据](https://github.com/juglanshutao-sudo/codex-random/blob/a91f127e88b4d9645f14ecf70f6a61474b21c0c9/projects/revisit-carry--b50fa832--p11/evidence/v3-heritrix.jsonl) · [复验](../../../projects/revisit-carry--b50fa832--p11/reviews/final.md) |
| P12 | [这条街可以倒读](../../../projects/street-both-ways--b50fa832--p12/README.md) | 交互与艺术 | 沿九站街道随母女逆向重读同一张借条。可并排对读两次实际行程，也可退到当时知道的那一步。48 条路线可抵达结尾并完整重放，六封不同署名的回信随行程选择出现。 | [证据](https://github.com/juglanshutao-sudo/codex-random/blob/ccdc06c52006641f615717e6a0bdf3ae56200b94/projects/street-both-ways--b50fa832--p12/evidence/v3-engine.txt) · [复验](../../../projects/street-both-ways--b50fa832--p12/reviews/final.md) |
| P13 | [语法分岔点](../../../projects/peg-witness--b50fa832--p13/README.md) | 基础系统 | 为两版有序选择文法找出改变解析结果的最短输入。引号字段示例把最长六字符的 69,810,262,081 个具体输入归为每版 1,093 种代表情形；另对 11,111 个输入逐一枚举，与压缩计算结果吻合。 | [证据](https://github.com/juglanshutao-sudo/codex-random/blob/ccdc06c52006641f615717e6a0bdf3ae56200b94/projects/peg-witness--b50fa832--p13/evidence/quoted-cover.txt) · [复验](../../../projects/peg-witness--b50fa832--p13/reviews/final.md) |
| P14 | [旧数重算](../../../projects/vintage-ledger--b50fa832--p14/README.md) | 基础系统 | 按当时可见的统计版本重算报告。逐格核对费城联储工作簿的 32 格数据，分清 2024 年第一季实际 GDP 在两个发布版本间上修 2,947 亿美元，以及人为错录样例在本地更正的 180 亿美元。 | [证据](https://github.com/juglanshutao-sudo/codex-random/blob/ccdc06c52006641f615717e6a0bdf3ae56200b94/projects/vintage-ledger--b50fa832--p14/evidence/v3-workbook-audit.txt) · [复验](../../../projects/vintage-ledger--b50fa832--p14/reviews/final.md) |
| P15 | [拼回版纸](../../../projects/seam-sheet--b50fa832--p15/README.md) | 创作工具 | 用重叠线索拼回乱序纸样，遇到歧义让制作者指定锚点。四页案例由 24 种排法缩至 6、2、1 种；两种 PDF 渲染器均能读出缺页标记，数字文件中两个扣位中心相距 100.00 毫米。 | [证据](https://github.com/juglanshutao-sudo/codex-random/blob/22c1f5187d78aaad1bfcbd0a8f42163ca08a1ff6/projects/seam-sheet--b50fa832--p15/evidence/v4-marker.txt) · [复验](../../../projects/seam-sheet--b50fa832--p15/reviews/final.md) |
| P16 | [异读校本](../../../projects/ocr-jury--b50fa832--p16/README.md) | AI 工作流 | 从有标注文本学习字符误差，再合并同一 OCR 引擎的三种识读。留出的 9 行共 414 个参考字符，合并结果需 3 次编辑，两个基线均需 4 次。整行漏识会进入人工队列，差异仅来自一份小文档。 | [证据](https://github.com/juglanshutao-sudo/codex-random/blob/ae4e06cddb776710924cc88531f8f09b9e7ee8da/projects/ocr-jury--b50fa832--p16/evidence/evaluation.json) · [复验](../../../projects/ocr-jury--b50fa832--p16/reviews/final.md) |

## 有待现实场景验证的结论

- **玩家、听众、读者。** 《替场，开幕》尚未取得五人试玩反馈，立项时提出的“至少三人能解释提前搬椅子的价值”仍待检验。《瓷时》的五人盲听收到 **0/5 份答卷**，至少三人能否在终段辨认开头动机仍待检验。《这条街可以倒读》尚未分两组组织真人首读，两组各有三分之二能否复述共同事实并说明各自对归还钥匙动机的解读，以及实际所需时长，均未知。三者的作品、素材与可操作入口见上表。[创作立项卡](discovery/creative.json) · [听辨流程与判据](../../../projects/porcelain-hours--b50fa832--p10/study/facilitator.md)
- **实体输出与现场采集。** 盲文分册的证据来自 PEF 及对照清单，纸样证据来自数字 PDF 的坐标与栅格化结果。压印走纸、纸样打印缩放和缝制成衣仍需实体设备。样方与降雨研究的实验数据来自模拟；雨量上下界还要求精确且完整的翻斗时刻和适用的强度上限。报纸勘合例子的手工表与 XML 同源，实物报纸和独立馆员尚未交叉核验。[盲文复验](../../../projects/emboss-fold--b50fa832--p04/reviews/final.md) · [纸样复验](../../../projects/seam-sheet--b50fa832--p15/reviews/final.md) · [雨量复验](../../../projects/rain-interval--b50fa832--p07/reviews/final.md) · [报纸复验](../../../projects/spread-ledger--b50fa832--p02/reviews/final.md)

## 执行与复现

主智能体盘点基线上的 63 项历史作品，从 24 个候选中选择 16 项。另一批率先登记了两项机制相近的课题，本批在正式登记前换为窄峰积分研究和 WARC 再访提取。远端共同登记接受的序号为 17—32。[启动、并发与登记事务](start.md) · [候选取舍](discovery/selection.md)

Linux x86_64 云环境同时最多运行主智能体和六个子智能体。16 位项目负责人分别负责 P01—P16，按可用席位分波。普通项目由独立评审实际操作，P05—P08 各由三位独立评审分别负责资料、方法和复现。修订后的软件或实验再交给独立复验者。项目目录保存各轮代码、样例、迭代记录和评审；具体 Python、Node、Chromium、FFmpeg 等依赖版本随项目记录。[主智能体复核](lead-verification.md) · [研究项目评审示例](../../../projects/hidden-peak--b50fa832--p05/reviews/)

重跑单项时，从该项目 README 进入，用表内“复验”所列提交和命令重建结果；要恢复批次工作，从项目清单的状态、共同登记和分支保存记录定位下一步。[批次项目清单](README.md) · [共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-b50fa832)
