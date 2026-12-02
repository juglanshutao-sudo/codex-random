# 自主研发实验室 · 批次 20261201-af1d1e5384

**16/16 项均已完成开发、独立复验，并已合入默认分支 `main`**，覆盖七类。P01–P04 完成四项探索研究，P05–P08 完成四项有公开工作流或用户问题依据的工具。每个项目的可运行命令和冻结提交汇在[验收记录](verification.md)。

## 先体验这三项

- **玩一局 Twist Domino。** 从第一包选牌开始，留意末轮交叉后哪些端点会相遇。结束后重放 12 手，比较最后一张牌翻转前后的闭合得分。[玩法与本地启动](../../../twist-domino--af1d--p09/README.md)
- **看一套 Burr Field 印样。** 连看同一灯塔版的四次状态，再打开灯室局部，对齐栏杆周围的点纹。这样能辨认哪些亮线来自磨光、哪些纹理一直留在版上。[四次试印](../../../burr-field--af1d--p10/examples/low-water-states.png) · [局部放大](../../../burr-field--af1d--p10/examples/low-water-detail.png)
- **用 11 秒听 Stem Apprentice 的输出。** 对照带依次播放混音、底鼓、军鼓、踩镲和静音踩镲后的合奏，五段使用相同电平。然后可以用自己的独奏样本重训。[试听 WAV](../../../stem-apprentice--af1d--p12/evidence/audit/audition.wav) · [训练与分轨](../../../stem-apprentice--af1d--p12/README.md)

## 逐项交付

源码链接进入各项目目录，README 给出启动或复跑命令。独立评审保存被检查的 Git 快照、输入和判断依据。

| 槽位与项目 | 类别 | 适合谁用，机制怎样工作 | 状态与实际证据 | 源码、产物与独立评审 |
|---|---|---|---|---|
| P01 **Crossing Drift** | F · 工程与科研 | 判断谐振子报时误差主要来自轨迹还是阈值定位。用相同相位的解析端点和 Verlet 端点分别比较线性插值与三次 Hermite 插值。 | 已复验。研究结论为假设在登记范围内获支持。第八次上穿、步长 1/16 时，两法的中位误差之比在解析端点为 15,444，在 Verlet 端点为 0.986。 | [源码](../../../crossing-drift--af1d--p01/) · [产物或记录](../../../crossing-drift--af1d--p01/evidence/results/verdict.json) · [独立评审](reviews/P01-final.md) |
| P02 **Shard Census** | G · 基础系统 | 为分布式去重查询选择摘要传输方式。整段读取与逐页堆归并共用同一 bottom-k 签名，并分别记录字节数、请求次数。 | 已复验。研究结论为载荷节省假设获支持。288 个签名对照全匹配，32 个主条件节省中位数为 84.42%。每请求另计 2,048 字节后，节省中位数变成 −4.09%。 | [源码](../../../shard-census--af1d--p02/) · [产物或记录](../../../shard-census--af1d--p02/evidence/summary.json) · [独立评审](reviews/P02-final.md) |
| P03 **Horner Witness** | F · 工程与科研 | 检查重根附近究竟丢了多少位。以相同的二进制输入比较普通与补偿 Horner 法，用精确分数判断近似真值的最终舍入。 | 已复验。研究结论为联合假设被反驳。183/209 个适格样本达到补偿精度门槛，但在 480 个主样本中，160 位十进制参照仍有 9 个舍入错误，超过预定的零错误上限。 | [源码](../../../horner-witness--af1d--p03/) · [产物或记录](../../../horner-witness--af1d--p03/evidence/report.md) · [独立评审](reviews/P03-final.md) |
| P04 **Interface Ledger** | F · 工程与科研 | 判断为积分器提供材料分界位置能省下多少误差。四种 Gauss 积分策略使用相同函数调用预算，分别控制分界提示与自适应细分。 | 已复验。研究结论为四个登记条件全部满足。在 140 次调用下，精确分界加自适应对均匀基线 78/78 全胜，中位误差之比为 602.70。把分界移到均匀网格边上，该比值降至 11.51。 | [源码](../../../interface-ledger--af1d--p04/) · [产物或记录](../../../interface-ledger--af1d--p04/evidence/summary.json) · [独立评审](reviews/P04-final.md) |
| P05 **Berger Desk** | C · 实用独立软件 | 帮助循环赛裁判发现写错的轮空、执色和结果。按 Berger 表重建轮次，把每个疑点定位到原成绩单，再生成逐轮积分和交叉表。 | 已复验。五人赛首名 3 分，两位 2.5 分并列第二。独立打乱成绩单并清空两局后，终局闸门准确指出物理第 3、15 行，早期轮次排名未受后续结果影响。 | [源码](../../../berger-desk--af1d--p05/) · [产物或记录](../../../berger-desk--af1d--p05/evidence/timeline.json) · [独立评审](reviews/P05-final.md) |
| P06 **Night Submission** | C · 实用独立软件 | 让测光者在批量上报前回到有问题的原记录。读取 AAVSO Extended 文件的分隔符、观测者和日期指令，区分检测与上限，还能跨文件查重。 | 已复验。正常观测 3/3 通过，含两次检测和一次上限。故障样例的四条观测产生七个错误和一个警告。跨文件重放也能区分相同记录和同一观测的不同星等。 | [源码](../../../night-submission--af1d--p06/) · [产物或记录](../../../night-submission--af1d--p06/README.md) · [独立评审](reviews/P06-final.md) |
| P07 **Term Ferry** | C · 实用独立软件 | 帮注释策展人把可自动替换的旧术语与需逐行复核的建议分开。沿 OBO 别名和正式替换链保存行证据，并把输入字节摘要绑定到本次迁移。 | 已复验。31 MB 的 GO 原始归档重放得到 3 项迁移与 5 项人工审核。运行中原子替换普通及压缩本体文件，两次各处理 15,000 条，清单均记录实际解析文件的摘要。 | [源码](../../../term-ferry--af1d--p07/) · [产物或记录](../../../term-ferry--af1d--p07/README.md) · [独立评审](reviews/P07-workflow.md) |
| P08 **Ladder Fit** | C · 实用独立软件 | 为台架从现有料盘选上下臂。枚举可装配有序电阻对，计算负载、电源和两臂独立变化时的电压边界、电流与连续耗散峰值。 | 已复验。夹具仅 1/7 组可行，上臂达 65.751 mW。独立构造的 20 V 电路中，两个端点和标称点均过关，工具找到 20 kΩ 匹配点的 5.000 mW 峰值，超出限额 0.001 mW。 | [源码](../../../ladder-fit--af1d--p08/) · [产物或记录](../../../ladder-fit--af1d--p08/evidence/revisions.md) · [独立评审](reviews/P08-final.md) |
| P09 **Twist Domino** | B · 完整游戏 | 与电脑争夺可见牌包，尝试在终局两轨交叉时得分。双端骨牌可翻转并有限次换轨，玩家可检查当前牌包的搜索分支并回放整盘。 | 已复验。真实浏览器完成 12 次选牌、重载、交叉闭合和 JSON 回放往返，比分 8–18。独立全键盘对局打出 7–18，逐轮焦点与终局回放可用。 | [源码](../../../twist-domino--af1d--p09/) · [产物或记录](../../../twist-domino--af1d--p09/docs/desktop.png) · [独立评审](reviews/P09-final.md) |
| P10 **Burr Field** | A · 视觉与交互作品 | 观察一处磨光如何改变版画。以方向性摇刀累积毛刺密度，在同一张数字印版上分次磨光，按同一坐标对齐印样比较。 | 已复验。中文日蚀配方重新打样像素完全一致。独立相减得到 122,661 个像素中 20 个提亮至少 12 灰阶，最大提亮 28，三幅局部放大图与独立取样逐像素相符。 | [源码](../../../burr-field--af1d--p10/) · [产物或记录](../../../burr-field--af1d--p10/examples/low-water-detail.png) · [独立评审](reviews/P10-final.md) |
| P11 **Taper Atelier** | D · 创作工具 | 为共轴分段纸罩制作可量尺裁片。各层共用一组分片数，将圆台展开为环扇、圆筒展开为矩形，并配定位线、接舌与装配表。 | 已复验。拒绝会压过相邻片的接舌、定位输入空字段并给长页名留出空间。实测九页 PDF 的 50 mm 校尺为 49.999 mm，四种环围量规的矢量周长误差均小于 0.01 mm。 | [源码](../../../taper-atelier--af1d--p11/) · [产物或记录](../../../taper-atelier--af1d--p11/evidence/bell-lantern.pdf) · [独立评审](reviews/P11-final.md) |
| P12 **Stem Apprentice** | E · AI 工作流应用 | 听完一段混音后，单独导出底鼓、军鼓或踩镲。从标注独奏学习非负谱模板，用软掩码重建各声部，并用同音色反例检查可分性。 | 已复验。11 项测试通过。合成打击乐上学习模型较静态基线的平均优势在干净条件为 8.84 dB，在 0 dB 加性噪声下为 0.60 dB。截断 WAV 被拒绝且无输出目录。 | [源码](../../../stem-apprentice--af1d--p12/) · [产物或记录](../../../stem-apprentice--af1d--p12/evidence/audit/audition.wav) · [独立评审](reviews/P12-final.md) |
| P13 **Cell Reckoner** | G · 基础系统 | 查清一次排程表修改影响的单元格及出错根因。替换公式依赖边，仅传播受影响的重算，沿强连通分量给出可验证的循环和下游路径。 | 已复验。两个 1e308 的均值和六个精确数值对照通过。独立构造的工作簿辨出五个可达根因，修复并重开后减至零，最终值为 24。 | [源码](../../../cell-reckoner--af1d--p13/) · [产物或记录](../../../cell-reckoner--af1d--p13/evidence/multiple-causes.txt) · [独立评审](reviews/P13-final.md) |
| P14 **Splice Folio** | G · 基础系统 | 沿草稿、分支与定稿查询同一字符从哪里来、又去了哪里。持久化片段表引用不可变 Unicode 源块，跨稿借文后仍可按源码点反查。 | 已复验。8 个进程带同一旧版本同时写入，仅 1 个成功。独立复跑覆盖 241 个版本、3,133 次来源结果对照。损坏源块的三条读取命令均返回 2 且无残缺正文输出。 | [源码](../../../splice-folio--af1d--p14/) · [产物或记录](../../../splice-folio--af1d--p14/evidence/v3-history.json) · [独立评审](reviews/P14-final.md) |
| P15 **Escapement Room** | B · 完整游戏 | 用钟声提前、迟到与漏响推回机芯配置。设置轮比、棘爪相位和第二只钟的输入源，逐拍比较声音、指针和留存的纸带。 | 已复验。五章共有 328 组设置。首个错音可沿输入、分频轮、棘爪、钟声回溯。第四章对比直连与级联时，同一拍分别收到两个和一个输入；改变对照线路后仍保留玩家的调校与存档。 | [源码](../../../escapement-room--af1d--p15/) · [产物或记录](../../../escapement-room--af1d--p15/evidence/signal-path.png) · [独立评审](reviews/P15-final.md) |
| P16 **Tableau Post** | G · 基础系统 | 把一个词变成一对 Young 表，再逐步恢复原词。RSK 行插入、反向顶出与带位置的 Knuth 变换，让同类词的等价链可逐步核验。 | 已复验。17 项测试通过。独立者用等长但不同位置的正确最长弱递增子序列替换证书后验证通过，倒序和布尔位置被拒绝。两个示例词可用位置 1 的一次 K1 变换互达。 | [源码](../../../tableau-post--af1d--p16/) · [产物或记录](../../../tableau-post--af1d--p16/docs/verification.md) · [独立评审](reviews/P16-final.md) |

## 四个实际需求从哪里来

| 项目 | 公开来源中可观察的工作 | 本项目据此作出的产品选择 |
|---|---|---|
| Berger Desk | 循环赛组织者询问奇数人数时如何逐轮确定轮空棋手。FIDE 手册给出标准 Berger 表。[原始提问](https://chess.stackexchange.com/questions/24559/how-do-i-determine-the-bye-player-in-a-given-round-of-a-round-robin-tournament) · [FIDE 手册](https://old.fide.com/component/handbook/?id=184&view=article) | 把每轮轮空显式写成一行，按比赛原表定位颜色、错轮与重复出场。 |
| Night Submission | AAVSO 的 DSLR 观测手册描述观测者从测光软件或电子表格准备批量上报文本的步骤。[观测手册提交章节](https://www.aavso.org/sites/default/files/publications_files/dslr_manual/AAVSO_DSLR_Observing_Manual_V1-4.pdf#page=81) | 本地预检保留文件、物理行和字段，观测者可以回源修正、重新导出。最终接收仍由上报服务判定。 |
| Term Ferry | GO 的 RNA 过程术语废弃工单列出 108 条 EXP 注释，同时涉及正式替换和逐条重新审注。[GO 工单 25259](https://github.com/geneontology/go-ontology/issues/25259) | 仅沿确定的替换链自动迁移，保留专家建议、分叉、循环与原注释记录的关系。 |
| Ladder Fit | 电池测量电路的作者记录了 0.838935 V 的仿真值和约 0.513 V 的万用表读数。回答者假设仪表内阻为 1 MΩ，算得约 0.56 V。[搭建者原帖](https://electronics.stackexchange.com/questions/542909/voltage-divider-returns-incorrect-voltage-reading) | 负载阻值进入电路模型。随附样例复算得 0.559149 V，库存与耗散检查则针对下一步选型。帖中仪表实际内阻未经测量。 |

## 执行、审查与复现

本批在隔离 Linux x86-64 工作区开发，主智能体负责 Git 和集成，最多六个子任务同时运行。项目按波次分配独立目录，作者与复核者分工。四项探索分别接受理论、方法、复现审查，再由独立评审从固定提交重跑。图形项目的记录包含先读实际作品或截图的观察，再运行浏览器或 CLI。各项目证据的深度和适用边界见表中原件。[启动记录](startup.md) · [16 份登记](claims.json) · [候选取舍](selection.md) · [评审目录](reviews/)

复验使用过 CPython 3.12.14、Node、Chromium 和 SQLite。音频模型需要 NumPy、SciPy，版画使用 NumPy、Pillow，部分数值图和独立根求解检查另用 Matplotlib、SciPy。复跑每一项时，从其 README 指定的项目目录执行命令，并为会产生文件的实验指定新目录。归档音频为合成打击乐，真实录音的分离表现尚待验证。分片实验是合成通信模型，纸罩实尺数据来自 PDF 数字测量，实纸印刷与装配尚未验证。电路工具依赖设计者提供的线性直流参数和降额后的功耗上限。

共同登记提交在推送后经过 fetch 和树对象核对。批次源代码与独立复验使用表中各自的冻结版本。[共同登记提交](https://github.com/juglanshutao-sudo/codex-random/commit/cdfbd72abdc62f3f4b2541ea78c1f88f12962075) · [批次工作分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-af1d1e5384) · [统一展示目录](../../catalog/README.md)

复验关闭了本批全部关键问题。Ladder Fit 的功耗结论以给定额定值和线性直流模型为界，纸艺精度来自导出的矢量图及 PDF 测量，真实材料和打印机仍会影响装配。Stem Apprentice 的持出样本来自合成敲击，同音色声源的分离收益为零。

各项目负责人依次为 /root/p01 至 /root/p16。四项研究的理论、方法和独立复现职责分别由 /root/research_theory、/root/research_method、/root/research_reproduce 承担，四份冻结版本的末次复跑由 /root/p12 承担。普通项目按项目借调其他负责人或由未参加该项目实现的主智能体评审。各目录的 project.json 保存作者与全部评审任务身份。

## 远端交付回执

推送后重新 fetch，读回 16 个项目目录的全部 324 个跟踪文件。发布分支与默认分支的 16 棵项目树逐项相同，根 README 可进入统一目录。此次生成的 858 个目录条目保留了整合前的所有项目。本批 16 份展示和复验链接均已核查，共同登记中的选题序号 990–1005 均已更新为 completed。[源码发布提交](https://github.com/juglanshutao-sudo/codex-random/commit/8517d0362a25b5856b7b138b4cd961fb3a4a9b1f) · [默认分支整合提交](https://github.com/juglanshutao-sudo/codex-random/commit/b18784db7d19107ad59402952ddc1042b49a1cfc) · [登记结项提交](https://github.com/juglanshutao-sudo/codex-random/commit/a9ffd8897a6e19dce949c6e77c912f86dc3a0594) · [逐项目树与版本回执](delivery.json)
