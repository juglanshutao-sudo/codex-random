# 自主研发实验室 · 20261202-4e21931763

16 个已登记项目。已经完成独立终验的项目为 16 个，其中探索研究 4 个、具有公开工作流需求依据的软件 4 个。下表把实际评审结果与冻结版本对应。

解压独立合集，在顶层运行 `python -m http.server 8090`，浏览器打开 `http://localhost:8090/`。仓库检出可从本批 [作品目录](index.html) 开始，每项附本地运行命令和作品原件。Python、Node.js、NumPy、SciPy、Chromium、FFmpeg 等依赖按各项目说明安装。

| 项目 | 类别与核心机制 | 阶段及实际证据 | 体验、源码、审查 |
| --- | --- | --- | --- |
| P01 最后一层化石 | 工程科研 · 按采集努力改变删失观测模型，对比等努力末现估计 | 独立复验通过。144,000 条基础剖面和 192,000 个聚类模拟可复现。极低采集努力反例得到 41 m 或超窗；有限区间与总体覆盖分开报告。 [fba26b2f](https://github.com/juglanshutao-sudo/codex-random/commit/fba26b2fb24bbf31e3d1df4b1e01cb8b3c11e5bf) | [体验](../../../fossil-last-bed--4e21931763--p01/demo.html) · [源码与运行](../../../fossil-last-bed--4e21931763--p01/README.md) · [审查](reviews/P01/) |
| P02 只升不降的存储页 | 基础系统 · 单调位可达图上的保底与期望动态规划及贪心 | 独立复验通过。1,932 张三位表中有 192 张会受平局策略影响；给出的四位反例中，允许多翻一位使期望寿命增加 3/8 次写入。 [4fac197b](https://github.com/juglanshutao-sudo/codex-random/commit/4fac197b3d08d89d377e3b2ca9cff7f30828c7c7) | [体验](../../../monotone-page--4e21931763--p02/examples/replay.json) · [源码与运行](../../../monotone-page--4e21931763--p02/README.md) · [审查](reviews/P02/) |
| P03 相步失准以后 | 工程科研 · 多帧相移合成与解调，比较固定和自校正估计的循环误差 | 独立复验通过。405 组基础曝光和 936 组新增扫描全部复现。初相位中心改变时，共步长拟合的误差收益从 +0.0118 变为 −0.6867 rad，窄残差谷仍可误导。 [06b37c86](https://github.com/juglanshutao-sudo/codex-random/commit/06b37c86838edeea9243cc3dde83e325f557bb97) | [体验](../../../fringe-detune--4e21931763--p03/evidence/centers.png) · [源码与运行](../../../fringe-detune--4e21931763--p03/README.md) · [审查](reviews/P03/) |
| P04 磁鼓的下一扇窗 | 基础系统 · 在取指/执行延迟与旋转周期下联合安排字位，对照小图最优布局 | 独立复验通过。四例预选布局的最坏额外等待分别为 16、0、8、4 拍每圈；满轨案例 319 种同分布局中仅两种同时改善次要路径。 [d24ef171](https://github.com/juglanshutao-sudo/codex-random/commit/d24ef171c830ee274c2e4c47b7d8296901c9ad2f) | [体验](../../../drum-window--4e21931763--p04/demo.html) · [源码与运行](../../../drum-window--4e21931763--p04/README.md) · [审查](reviews/P04/) |
| P05 一条断面的流量 | 实用软件 · 中断面法按垂线代表宽度及测速规则积分，逐区输出贡献和质量提示 | 独立复验通过。USGS 实测断面复算为 59.761145 ft³/s；独立逐格对照 30 个实测站和 4 个手算站，改位样例可解释净差 −1.1 m³/s。 [ff7c532e](https://github.com/juglanshutao-sudo/codex-random/commit/ff7c532e49c0aa42a46444595af64c431d85aa77) | [体验](../../../wading-section--4e21931763--p05/evidence/deer-creek/section.svg) · [源码与运行](../../../wading-section--4e21931763--p05/README.md) · [审查](reviews/P05/) |
| P06 后台换装工作单 | 实用软件 · 从穿脱转换、衣物所在位置和人员时间窗口推导后台任务 | 独立复验通过。封路后仍需 4 人。保留分工时改派 2 项、步行 51 秒；按最短走时需改派 3 项、步行 0 秒。四页交班单可重新打开。 [f085bda2](https://github.com/juglanshutao-sudo/codex-random/commit/f085bda27fa232857cc618fca5bf23f166d3b3eb) | [体验](../../../wardrobe-track--4e21931763--p06/demo/closed-amendments.html) · [源码与运行](../../../wardrobe-track--4e21931763--p06/README.md) · [审查](reviews/P06/) |
| P07 气密试验归算台 | 实用软件 · 幂律拟合、零压修正及参考压差换算，显示残差和可用边界 | 独立复验通过。DTU 12 点得到 Q50=399.713 L/s。两场改单场、导出中断和并发写入均获复验，舍入端值另经枚举核对。 [ccffb70a](https://github.com/juglanshutao-sudo/codex-random/commit/ccffb70af8e073c391d57d624577d349326cc68e) | [体验](../../../pressure-fit--4e21931763--p07/demo.html) · [源码与运行](../../../pressure-fit--4e21931763--p07/README.md) · [审查](reviews/P07/) |
| P08 泳池排道簿 | 实用软件 · 循环编组与中心向外道次分配、并列的可复查抽签 | 独立复验通过。官方 84 人报名与 9 组出发单已核对。四次修订可校验继承关系，另一个样例生成可重新打印的 5 页 R04 出发单。 [4a1ce662](https://github.com/juglanshutao-sudo/codex-random/commit/4a1ce662a7d899784eeb2d5dd079432f3672fe68) | [体验](../../../lane-draw--4e21931763--p08/demo/revision/index.html) · [源码与运行](../../../lane-draw--4e21931763--p08/README.md) · [审查](reviews/P08/) |
| P09 退潮换壳局 | 游戏 · 大小适配、壳交接与时机资源构成可逆推的链式游戏 | 独立复验通过。三关 381 条完整棋谱已穷举，独立模拟核对 549 项策略数值；同页切换和后退可恢复待执行动作。 [a744b019](https://github.com/juglanshutao-sudo/codex-random/commit/a744b019e1c511ce426bdecaa2e786df1ad55f03) | [体验](../../../shell-after-tide--4e21931763--p09/index.html) · [源码与运行](../../../shell-after-tide--4e21931763--p09/README.md) · [审查](reviews/P09/) |
| P10 夜班的两台打字机 | 视觉与声音 · 通过速率与音区间距改变两声部的知觉分组，回归共享节奏 | 成品及技术独立复验通过，真人听感待测。78.142 秒的三幕原曲可重建，三声部模式和四个区间的 12 种 WAV 导出逐样本一致。立项允许注明缺测，尚无真人节奏或声部辨识回执。 [db082987](https://github.com/juglanshutao-sudo/codex-random/commit/db082987a3fada541271789b1ec775afda6fb428) | [体验](../../../night-shift-duet--4e21931763--p10/index.html) · [源码与运行](../../../night-shift-duet--4e21931763--p10/README.md) · [审查](reviews/P10/) |
| P11 省道搬家 | 创作工具 · 围绕造型点切开/合拢扇形，重建边线与省脚 | 独立复验通过。54 对刚体变换与四页 A4 数字纸样通过复核。手机图标注 12.5 px，50 mm 标尺在 PDF 中为 49.99916 mm。 [67348c5d](https://github.com/juglanshutao-sudo/codex-random/commit/67348c5d3355e3cd8ae527ea316c170d5538db5a) | [体验](../../../dart-apex-studio--4e21931763--p11/index.html) · [源码与运行](../../../dart-apex-studio--4e21931763--p11/README.md) · [审查](reviews/P11/) |
| P12 末班车从书里开过 | 视觉与声音 · 分层遮挡、视锥净空和折叠间距同时控制叙事显隐 | 独立复验通过。七页剪装册的试片与六层数字模型一致。横移 8 mm 后，守灯窗的可读样点从 85 降至 52，复位恢复到 85。 [4ee7510b](https://github.com/juglanshutao-sudo/codex-random/commit/4ee7510bb3ec8c27c052fb0f21e8299552a9efd6) | [体验](../../../last-train-peepshow--4e21931763--p12/index.html) · [源码与运行](../../../last-train-peepshow--4e21931763--p12/README.md) · [审查](reviews/P12/) |
| P13 端口二重奏 | 基础系统 · 主端口相连才可重写，边界接回与线性布线验证 | 独立复验通过。315 个两步交换方块通过独立的线路和回环计数；原输出覆盖反例已拒绝，保存的求和网可重开为 3。 [7a8db68d](https://github.com/juglanshutao-sudo/codex-random/commit/7a8db68df3c9ea6a328382f5aacadd2f46b9115d) | [体验](../../../port-duet--4e21931763--p13/evidence/demo.txt) · [源码与运行](../../../port-duet--4e21931763--p13/README.md) · [审查](reviews/P13/) |
| P14 三角通行税 | 游戏 · 提案方选位置和两色，对手定色；每方一次封印可指定落色，提案方收取新完成三色面的分数 | 独立复验通过。七段可填写棋纸改为白底，黑笔对比 21∶1；四手纸谱复开为 2∶2，可续至 4∶3。独立求解核对了首手九种提案、答色与封印分支。 [58dcb914](https://github.com/juglanshutao-sudo/codex-random/commit/58dcb914c767f96279f66d0100d3e7444b0f62fd) | [体验](../../../triangle-toll--4e21931763--p14/index.html) · [源码与运行](../../../triangle-toll--4e21931763--p14/README.md) · [审查](reviews/P14/) |
| P15 黑白转色谱 | 视觉与声音 · 用不同半径的弧、遮光扇面和相位编码生成三张可裁纸盘，并按角位分析每环脉冲 | 独立复验通过。从三版实际 PDF 抄录九组十格，校读页正确辨出 −2、0、+2 格偏差。手机步进时整盘仍可见，真人色感未测。 [94462042](https://github.com/juglanshutao-sudo/codex-random/commit/94462042183815bee84a5257495810099e6f5cac) | [体验](../../../inkphase-discs--4e21931763--p15/index.html) · [源码与运行](../../../inkphase-discs--4e21931763--p15/README.md) · [审查](reviews/P15/) |
| P16 递降印契 | 基础系统 · 大小变化图复合与幂等自回路的严格自降条件 | 独立复验通过。400 个双过程样例中的 240 个可循环程序均未误证。1,152 个自环的可行性与固定点检查通过，旧证书可重放。 [7ff40f8c](https://github.com/juglanshutao-sudo/codex-random/commit/7ff40f8c5b1bcc568102f60337462ed245e7176c) | [体验](../../../descent-seal--4e21931763--p16/evidence/v3.txt) · [源码与运行](../../../descent-seal--4e21931763--p16/README.md) · [审查](reviews/P16/) |

## 选题、审查与运行环境

先查登记和总索引，再按核心机制对照近邻项目。本批选题时登记序号为 1176–1191；每项的三个公开参照、所学能力及局限由四组原始调研记录保留。[立项与备选](candidates.json) · [研究](discovery/science.json) · [工作需求](discovery/practical.json) · [艺术与工艺](discovery/creative.json) · [系统与机制](discovery/systems.json) · [登记依据](REGISTRATION.md)

16 位项目负责人各自实现一项，主智能体负责登记、固定版本、额外边界检查与整合。实际并发上限 7，含主智能体。研究分别由三位独立评审检查来源与已有工作、方法与实现、复现与反例。普通项目按工作流、创作或系统语义分配独立评审。记录列出实际执行者、命令和证据。[团队约定](WORK.md) · [运行环境及设计来源](START.md) · [初审与修正](REVISIONS.md) · [逐项冻结版本](checkpoint.json)

## 从哪件作品开始

- 想玩完整的一局，可打开 [《退潮换壳局》](../../../shell-after-tide--4e21931763--p09/index.html)。通关后回到关键的一潮，比较眼前多拿 5 分与最终多拿 4 分的两条路。
- 想看真实工作怎样改变，可打开 [《后台换装工作单》的分岗修订单](../../../wardrobe-track--4e21931763--p06/demo/closed-amendments.html)。对照哪些服装工需要交接，哪些后续提示也受封路影响。
- 想检验一个研究结论，可打开 [《最后一层化石》](../../../fossil-last-bed--4e21931763--p01/demo.html)。试着只看有有限上界的剖面，再把所有剖面放回分母，两种覆盖率差异很大。
- 想做纸上作品，可以 [下载《末班车从书里开过》的七页 A4 剪装册](../../../last-train-peepshow--4e21931763--p12/print-at-100.pdf)，先用第七页的原大试片核对层间距离与视窗。

## 核验边界

P01 和 P03 的研究数据来自合成实验，P02、P04 的结论限定于所声明的模型。P05、P07 和 P08 的公开样本、测量单位、数据原件与导出结果可在相应报告复查。P06 的岗位和行走时间依赖输入的舞台路线。

P10 的实际播放器、分轨、逐样本导出与三幕作品通过独立终验。此版没有收录真人盲听回执，陌生听者能否凭听觉区分两条声部仍待测。[单文件匿名听评](../../../night-shift-duet--4e21931763--p10/K17.html) · [独立判定](reviews/P10/final.md)

P11 的尺度核对到数字净样及 A4 PDF，尚未实体试穿。P12 和 P15 已检查打印文件、数字装配及采样，实物折装与真人观察尚待验证。P14 的纸谱通过 PDF 对比和手序转录复开验证。P13 两文件导出覆盖可捕获的写出失败，进程遭强杀或掉电时的多文件恢复尚无保证；交换证书针对所选的两步。P16 在证书能力范围内给出证明，无法证明时仍区分实际可执行循环与抽象路径。

## 取得本批文件

已检出仓库的读者可以在根目录运行以下命令。生成器按指定 Git 提交收集 16 个项目和全部相对链接，保留源码、原始演示、验证输出及独立审查。

```sh
python _lab/batches/20261202-4e21931763/pack.py ./20261202-4e21931763.zip --ref HEAD
```

[批次工作分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/batch-20261202-4e21931763) · [共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-4e21931763) · [仓库总索引](https://github.com/juglanshutao-sudo/codex-random/blob/main/_lab/catalog/README.md)

[合集入口的独立检查与问题记录](collection-review/README.md) · [桌面实屏](display-evidence/desktop.png) · [手机实屏](display-evidence/phone.png)

## 远端保存

本批 16 项在 [main 整合提交 f75f12d7](https://github.com/juglanshutao-sudo/codex-random/commit/f75f12d76b496b9dd15b895b0f51b6de5d7ea865) 中可逐项读取。公共索引由 1,551 项增至 1,567 项，旧条目全部保留，源校验和全部核对。共享登记的 16 个槽位已在 [37f52e3f](https://github.com/juglanshutao-sudo/codex-random/commit/37f52e3f7dc3f18895ccc00277a518a4ff52c9d7) 标记完成，回读时均指向上述整合提交。[逐项远端文件树与审查映射](delivery.json)

已从精确提交打包并重新解压，在 Chromium 中打开 16 个规范演示入口，桌面和手机六种筛选均符合项目分类。P10 进入可切换声部的播放器，P16 进入 V3 证书示例。已关闭独立抽检发现的七项过期展示状态及两项过期目标；生成的 159 份文档共 895 处相对链接在当时的发行包中均可解析。[发行包复验结果](collection-review/recheck.json)
