# 独立交付预检 · 20261202-d5305138

最新实际交付闭环见 [CLOSURE-1DB992.md](CLOSURE-1DB992.md) 及 [闭环机器记录](CLOSURE-1DB992.json)：原人实际回读 main 1db992ec，16 项 delivered、24 份最终报告、共同登记2e9d7cc6及统一目录均闭合。该签署后的证据追加归档不在原报告内预填。原payload签署见 [FINAL-9C3BD8.md](FINAL-9C3BD8.md)，事实回写审计见 [BOOKKEEPING-4342.md](BOOKKEEPING-4342.md)。此前固定候选见 [CANDIDATE-D3AE4C.md](CANDIDATE-D3AE4C.md)：17 个本批目录完整等价，1,167 条新基线旧目录与 417 条 keywords 完整保留，新增 16 项形成 1,183 条目录。领域冻结见 [PREINTEGRATION-684161.md](PREINTEGRATION-684161.md)：六项 Important 与三项 Minor 原人 closed，RA-M001 已由本原审计员关闭。前一检查点见 [FOLLOWUP-95c8a6.md](FOLLOWUP-95c8a6.md)。以下保留初次预检的明确版本快照。

审计员：`/root/release_audit`。本审计员未参与 16 个项目的生产实现，也未替代项目作者或原独立评审修正内容。所有本次写入限于 `release-audit/`；未执行 Git 写操作。审计使用 `verification-before-completion` 工作流。

## 结论与适用版本

**预检通过已完成的文件完整性、角色配额与入口检查；完整发布结论仍为 pending。** 本报告不是“16 项已经交付”的批准。当前固定检查点中，14 项已具备匹配最终生产摘要的独立 pass；P13、P16 最终报告、全部远端产物、最新主分支整合和回读尚待最终核对。完整交付计数仍为 **0 / 16**。

生产字节基线：`cb1977c644db69e08d3b51a6bfe82b93224fc299`。原始预检记录见 [preflight-cb1977/audit.json](preflight-cb1977/audit.json)。

后续固定检查点 `37514cb3067627d259b7c2a6eb8f476641d7f3c2` 已再次完整核验，增加 P08、P14 原评审最终报告后为 13 / 16；[完整记录](preflight-37514/audit.json)。`ab6e1e5af3ecb68adaabfa8d26d061eb1d266c36` 增加 P15 最终报告后为 14 / 16。逐路径差分证明该次检查点未改任何生产 canonical 文件；[差分与报告绑定](preflight-ab6e-delta.json)。

## 独立执行与证据

实际完整阅读了根说明书正文第 0—15 节，并阅读了本批 plan、COMMON、selected、state、recovery、登记回执、候选池摘要、相关 brief 与各项目参照/设计/迭代/负责人和说明材料。对状态、许可、恢复、平台、图像种类、需求与研究边界做了针对性核查，不宣称重新执行了各领域全部科学实验。

1. 从固定 Git 树读取 **3,406 个 canonical 文件，共 290,555,592 字节**，重新计算每个文件 SHA-256、模式、长度及项目规范摘要。16 个摘要均与作者冻结/相应最终评审一致。全部生产文件模式为 `100644`，没有生产 symlink 或 gitlink。完整逐文件清单在两个预检目录的 `source-manifests.json`。
2. 规范排除仅为 `project.json`、`docs/owner-report.md`、`docs/iterations.md`、`docs/reviews/**`。README、历史作者归档、其它 docs、输入、产物均在 canonical 内。作者的轻量 manifest 没有替代本审计的完整规范绑定。
3. 所有已填 metadata 的 demo、preview、review、owner/source/artifact/结果入口存在。生产 Markdown 相对链接检查未发现缺失。Python/C/C++/shell/TOML 运行与复现源扫描未发现 `/workspace/`、`/home/`、`/tmp/` 或本批其它项目目录的隐藏运行依赖。该扫描不把历史命令日志、独立评审隔离 fixture 的原始绝对路径误算成生产依赖。
4. 在检查前后逐字节确认上述 3,406 文件未变，再真实执行 16 项源目录 CLI `--help`。全部退出 0。另运行 P05 完整规划示例及 P06 十天求解、另进程重开验算，共 19 条顶层命令；[命令、退出码与原始 stdout/stderr](preflight-cb1977/entry-smoke/summary.json)。P05 内层演示真实记录 14 次操作、过期建议拒绝、改期与恢复相等；P06 独立本次运行得到 51 个节点、`optimal [1,100]`，另进程核验可行性与目标值通过。这不是新的轮子安装或全算法评审声明。
5. P16 六份分片 manifest 对应 18 个真实 Git blob。独立内存拼接、逐片/整文件摘要、大小与全部 ZIP member CRC 均通过，共 **102,194,442 字节**。没有把原始 NPZ 缓存或另一评审的大型 clean checkout 复制入交付。用户必须先运行 README 已明确的 `python3 tools/checkpoint_parts.py restore`。
6. P15 恢复记录中的 28 个文件摘要与固定树完全一致；三个 `blender-hero.png` 的新摘要分别匹配 fresh_rerenders，且确实不等于历史预期摘要。恢复记录、README 与 source/current manifest 的分工说明保留了这一差别。
7. 对 5 份实际、摘要匹配的电影执行 ffprobe：P16 原版、保守输运和对照三片均为 1920×1080 / 24 fps / 1728 帧 / 72 秒 / 单视频流；P14 V3 为 1000×720 / 24 fps / 216 帧 / 9 秒；P15 新片为 1100×760 / 12 fps / 232 帧 / 19.333333 秒。[分片、恢复、媒体原始审计](preflight-cb1977/payload-audit.json)。本审计仅新做容器/流元数据检查；完整解码与渲染的既有执行由对应原评审核验。
8. 实际打开 P13 cooperation-preview、P15 V3 poster、P16 conservative-contact-sheet。P13 图片在图内明确写明终端输出渲染且非浏览器截图，中文与坐标完整；P15 展示真实几何渲染和首抽/路径信息；P16 三章及 12 个编码帧有明确时刻和作品章节。[逐图观察与摘要](visual-spotcheck.json)。该抽查不声称现场试玩、影片实时播放或物理打印。
9. 独立读取已给最新主分支基线 `51013d63d9a10313c2ca5e61b091edcf8c270308`，实际运行原 builder `--check` 退出 0。目录为 1119 个唯一条目（1056 metadata + 63 legacy），其中 405 条含关键词，本批尚无条目。保存了每条行摘要、source 摘要、keywords 及根 README/生成器摘要，见 [catalog-baseline-51013.json](catalog-baseline-51013.json)。若最终基线前进，必须以届时新基线继续比较；本次基线记录不是最终整合结论。

## 槽位、负责人和审查矩阵

`selected.json` 与每份 `project.json` 的槽位、目录、负责人一致；16 个目录和 16 个 `/root/p01` 至 `/root/p16` 不同负责人均存在。没有把评审、调研、展示页或能力工具计为项目。四项研究对应 A/B/C 三位不同原评审；普通项目分别由 ops、systems、creative 原评审负责。

| 槽位 | 类别 | 文件数 | 本审计规范摘要前 12 位 | 固定报告状态（ab6e1e5） |
| --- | --- | ---: | --- | --- |
| P01 Bridge Ratio | F | 57 | d4a56cabbd0a | research A/B/C pass |
| P02 Sqrt Observer | F | 32 | 2b623e587214 | research A/B/C pass |
| P03 Constraint Rig | F | 65 | a696207fdb06 | research A/B/C pass |
| P04 Singularity Route | F | 85 | 17168cc1437a | research A/B/C pass |
| P05 Asset Turn | C | 21 | 10d67315a6aa | ops pass |
| P06 Roster Repair | C | 77 | 06534168c6eb | ops pass |
| P07 Plate Ledger | C | 578 | 93d970503ac5 | ops pass；两项原 Minor closed |
| P08 Wrench Fixture | C | 354 | fc6035e4143d | ops pass；原 Important closed |
| P09 Window Courier | G | 789 | 345a815d281d | systems pass |
| P10 Borrow Lens | G | 124 | 8a207bf19f62 | systems pass |
| P11 Boundary Vault | G | 77 | 05d4fa152469 | systems pass；原 Important closed |
| P12 History Witness | G | 203 | fe03a035b740 | systems pass；原 Important closed |
| P13 Shutterwatch | B | 141 | c469b85b640f | 原 creative 最终报告待冻结/核查 |
| P14 Pinjoint Score | D | 192 | 2eda0a107775 | creative pass；两项原 Important closed |
| P15 Interlock Forge | D | 328 | a20cd23dd210 | creative pass |
| P16 Tidemarks | A | 283 | 50fffbe2f1f1 | 原 creative 最终报告及 Important closure 待核查 |

固定树审查报告中的 reviewer 均不等于项目 owner；研究同一项目具有三个不同 reviewer。作者/主代理包装贡献不计作独立评审。当前平台 `list_agents` 实际观察为 root + 三个子代理，总计 4；批次计划、brief、state 与历史评审记录一致声明 4 总并发/3 子任务上限和分波执行。本后置审计没有获得所有历史工具调用的独立平台导出，不能把 metadata 自身说成操作系统级并发证明。主智能体保有实际派发历史，最终组织记录应继续对应这些真实任务标识。

### 共同登记

独立读取实际 Git 对象 `c5d1c1c403fdc54e439498305f5ecaf6950990f3` 及父提交 `656636f64b22df920f434169a64e0ff139d4681a`：16 个 claim_sequence 精确连续为 **1124—1139**，新增 16 个自身登记和 16 个自身事件，未更改任何原有其它批次 registry blob。再核对 `3a8594c3ab312244c157f695a28d6654dfeb74d1`，槽位、claim_event_id、负责人和原 sequence 仍保留；[独立登记证据](registry-audit.json)。这是对已保存登记事务的检查，不宣称这个提交永远是远端最新。

候选池保留 16 个立项和至少六个实质备选，涵盖 6 类成品；最接近课题的差异由 brief/recon 记录。本审计不通过标题不同就证明不存在相似机制；针对本批最接近的 P04 控制轨迹研究与 P14 动作创作，输入/操作/输出和承诺明显不同。

## 参照与配额

逐项材料包含至少三项相关的一手参照，明确阅读范围、采用机制和未达到的范围。参照没有被普遍包装为“已运行上游软件”。本审计读的是具体来源记录，并对需求配额中的官方来源重新访问抽查；没有重新体验全部 48 项上游作品。

| 槽位 | 三项主体参照 | 实际记录位置 |
| --- | --- | --- |
| P01 | JCGM 101；NIST TN 1297；NIST Uncertainty Machine | docs/references.md |
| P02 | FilterPy square-root 源码；pykalman；NASA TM-86847 | docs/design.md |
| P03 | LAMMPS RATTLE；GROMACS constraints；SUNDIALS IDA | docs/references.md |
| P04 | Modern Robotics；Buss IK；MoveIt Servo | docs/design.md |
| P05 | Snipe-IT；LibreBooking；Cheqroom | docs/design.md |
| P06 | OR-Tools scheduling；Timefold replanning；INRC-II | docs/references.md |
| P07 | SSI PlatePlanner；OSAT；Opentrons | docs/references.md |
| P08 | Modern Robotics force closure；Drake friction cone；GraspIt! | docs/references.md |
| P09 | RFC 2018；Kurose/Ross SR；ns-3 TCP | docs/references.md |
| P10 | Rust Book；rustc-dev-guide；Polonius | docs/research.md |
| P11 | FastCDC 原论文；Restic；Borg | docs/references.md |
| P12 | Herlihy/Wing；Porcupine；Knossos | docs/references.md |
| P13 | Harmonist；Klei/James Lantz；Cogmind/Kyzrati | docs/references.md |
| P14 | Blender IK；FABRIK；Synfig bones | docs/design.md |
| P15 | BurrTools；Puzzlecad；Recursive Interlocking Puzzles | docs/references.md |
| P16 | Harris GPU Gems；David Li Fluid Paint；Memo Akten SHM | docs/sources.md |

研究配额为 P01—P04，共 4 项；各自冻结假设/基线、实际数值结果、范围限制及三人独立复验存在。保留的否定/混合结果包括 P01 部分 MC cap、P02 归一化 H2 被反驳及非 PSD prior 不做概率归因、P03 相同力调用预算下 RK4 的优势、P04 可达目标下有限 poll 仍无进展。它们没有被本审计重写为普遍领先或理论证明。

selected 声明需求项目 10 项（P01、P03、P04、P05—P08、P11、P14、P15）。相关记录把官方工作流观察与本工具价值推断分开。最低 4 项配额有直接、具体依据：

- P05：序列资产借还/维修和预约缓冲；本审计重新读取 [Snipe-IT Inventory Basics](https://snipe-it.readme.io/docs/overview) 的单件身份、借还排他和状态规则。
- P06：缺勤后重新排班并保护已发布安排；本审计重新读取 [Timefold replanning](https://docs.timefold.ai/employee-shift-scheduling/latest/faq/planning-and-replanning) 的已发布任务固定与重排过程。
- P07：样本清单、QC、随机化、运行列表与图；本审计重新读取 [SSI PlatePlanner](https://github.com/ssi-dk/CD-MRG-PlatePlanner) 的具体工作流。
- P08：几何力闭合不自动保证有限执行器挤压力；本审计重新读取 [Modern Robotics 12.2.3](https://modernrobotics.northwestern.edu/nu-gm-book-resource/12-2-3-force-closure/) 的该区分。这支持教学/初步分析流程存在，不是客户或硬件需求实测。

另外实际重新打开 NIST Uncertainty Machine、LAMMPS fix shake/rattle、MoveIt Servo，确认 P01/P03/P04 的方法与工作流定位。P11/P14/P15 的来源记录也给出明确的保存恢复/动作创作/拼件制造工作流，不以市场、采访或产品采用数据计数。最终配额完成数仍必须与 16 项真实交付状态相乘，不能拿立项证据替代远端交付。

## 已报告事项与最终门

### RA-M001 · Minor · 原创复用许可需要明确范围

固定版本的 P01—P06、P16 没有自己的 LICENSE/COPYING/NOTICE，根也没有通用 LICENSE。它们有来源/原创归属说明，但不应由展示页暗示整个批次一律开放源码许可。本项是发布说明的边界缺口，不是代码故障，也不要求擅自添加 MIT。

主智能体已明确决定：在批次交付政策中说明**未额外授予未声明许可项目的原创复用权利；已有项目明确许可及第三方各原许可照常适用**。待最终 `RELEASE.md` 或等价发布说明实际保存后，本审计复核关闭。无需改变所有冻结源码或重跑算法。

### 尚未满足的最终完成门（不是作者算法新缺陷）

1. P13、P16 原评审最终报告/原 finding closure 保存；其摘要应仍匹配上述冻结源。当前聊天消息或作者“已修复”不得替代固定报告。
2. 16 个 `project.json`、state/progress、登记、gallery 对当前真实报告逐字段同步。旧阶段 history 可保留，但其日期/范围应明确。冻结 README 中仍有“V3 待审”字样，发布入口必须明确读者如何找到后续最终裁定，避免把旧作者快照误作最新状态。
3. 所有必要生产产物和最终评审原始证据在正常路径完整保存远端；临时 batch-owned SHA transfer 文件要按真实 Git blob 归位。一次部分 UI 上传成功不等于项目目录完整。
4. 在**最新**默认分支基线上生成全局目录与展示。保留旧记录、旧 keywords、旧手写说明；本批 16 项唯一且状态来自规范元数据。运行原 builder 的 `--check`，并由本审计对候选前后记录集合、元数据字段和 root README 做独立比较。
5. 主分支正常整合后，实际读取远端默认分支/提交/关键文件并绑定全部 16 项 source 及最终 review。工作分支成功、局部 blob 存在或本地 commit 均不能替代这一步。

本审计截至本预检未新增 Critical/Important 产品缺陷。上述发布门保持 pending；最终候选和远端回执到达后由本原审计员继续做实际核验并签发单独最终结论。
