# 自主研发批次 20261202-5fb1bc7f

模式为 `create_batch`。本批由一个独立主智能体负责 16 个稳定槽位，主智能体串行操作 Git。专属分支为 `lab/20261202-5fb1bc7f`。16 个项目均已完成 V0–V3 和最终独立复验，其中四项探索接受了三名评审的分别核验。[查看 16 项的运行方式、演示与逐项评审](projects.md)

## 基线和选题

读取 main 的 4.1 正文第 0—16 节，文件 Git blob 为 `dcbebc77acdb76aee25c3ddecd55c4c16fb619ad`。初始 main 为 `1ae619a2ca54a976ea9fa0d289d1cafdba5eaf9b`。适用范围内没有额外的 AGENTS.md。环境为 Linux、Python 3.12、Git 2.56、Node 24，提供 Chromium、NumPy、SciPy 及 FFmpeg。项目各自注明实际使用的依赖和命令。

[候选资料](discovery/)保存候选的来源、用途、难点和验收构想。[首轮机制比对](discovery/initial-screen.tsv)检查 16 题及 6 个备选。[增量比对](discovery/dedup.tsv)以读回的同期登记为据，核实了具体相近项目。界面方法研究固定在 Codex Designer 提交 `8485e3bc873d5c6395afc0cfbcbae52560ca8ce3`。[设计资料](discovery/designer.md)

共同登记初次接纳 16 条的提交为 `9f1a876f91b39dc81f93b22e9731319ad494e58a`。P01、P05、P09、P14 的原题与已登记作品有机制重合。替换均保留在同一批的 events 中。P09 的树自动机备选也让位给同期登记，最终采用可续跑、可证明分支完整的 Hensel 提升。P14 的新题集中于从实测松卷区间反推用料及有限库存排料；同期紧卷定长印样作为相邻作品保留在说明中。

[共同登记及事件历史](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-5fb1bc7f)

四个替换事件的共同登记提交为 `4321c8732d2970cc8a3e76edba2a2f4f3de0074e`。最终提交和核对结果另记于各槽位的 `integrated_commit` / `delivery_evidence`。

## 从哪里开始

- **玩一案《遗嘱柜》。** 打开南浦寄存所，先调查怀表，再比较两个补遗轮次。三案共有 20 份可选原卷。白塔案的 T41 和 T58 共享第一条线索，玩家要根据第二条线索决定把最后一枚调查额度花在哪里。[运行方法](../../../codicil-cabinet--5fb1bc7f--p11/README.md)
- **打开折页诗《退潮以后》。** 可以先在浏览器切换折序，再下载两页 A4 双面印样。作品把五种读序的 45 个要求落在 19 个共享物理字面上。把某一格改成矛盾要求，求解器会指出两种读态争用的同一字面。[工作台](../../../turnleaf-folio--5fb1bc7f--p13/index.html) · [双面印样](../../../turnleaf-folio--5fb1bc7f--p13/exports/duplex.pdf)
- **复核一次实际潮位换算。** 在 Datum Pier 的旧金山公开案例中，读者可追查为什么同一次小时水位在 MLLW 以上 0.518 m、在 MHW 以下 1.077 m，并检查 11 枚标石是否支持所用偏移。[运行与样例](../../../datum-pier--5fb1bc7f--p05/README.md)
- **做一次有反例的声学实验。** Duct Quarter 可以交换管道两端、改变中段长度和面积，检查设计频率失配时其他频率是否仍有可用带宽。离开设计点后的判定在实际窄屏和桌面工作流中都有覆盖。[实验入口](../../../duct-quarter--5fb1bc7f--p03/README.md) · [实测画面](../../../duct-quarter--5fb1bc7f--p03/evidence/v3/off-design.png)

## 团队、验证和适用条件

本批 16 个槽位分别由 `/root/p01` 至 `/root/p16` 承担。宿主并发上限为 7，含批次主智能体。选题阶段的设计、索引及四组候选研究由独立任务承担。四个探索课题分别由三名评审检查问题与原文、方法与实现、独立复现及反例；其余十二项按实用工具、系统与游戏、创作工具分组独审。V1 共 24 份项目级独审，每项的复验绑定冻结提交；四项探索均为可复现数值模型。

工程与科研分别研究扭转、投影逆问题、管道声学和散热边界。需求配额取四个有公开真实数据或工作流依据的独立软件，覆盖 NOAA 潮位、Volve 井轨、USGS 河流和 gbXML 建筑模型。P05–P08 的 README 和来源文件记录取样范围与出处。游戏难度尚无真人试玩样本，现场仪器精度、实体手机兼容性和纸艺成品的可制造性以各项目列明的试验范围为限。

[16 项统一展示与运行入口](projects.md) · [冻结版本](baselines.tsv) · [按项目的复验总表](verification/acceptance.json) · [远端共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-5fb1bc7f)
