# 批次启动与版本

本批独立运行 create_batch。主写者为本会话 /root，16 个槽位的负责人按各自工单分波执行。工作分支为 batch/20261202-b2cfc3913f，共同登记为 lab/coordination，正常交付分支为 main。

读取的 v4.1 说明书 Git blob 为 dcbebc77acdb76aee25c3ddecd55c4c16fb619ad。开工时 main 指向 24a96d4986a82d022abe003f65e5114b10cd2bd8。独立克隆及独立登记 worktree 起始无未提交或已暂存修改。根目录和本批路径没有适用的 AGENTS.md。其他团队文件不参与本批编写。初次检索目录 1,183 项，并读取 registry/README.md 和在研记录。Git 引用更新使用普通快进。

## 开发环境与验证

Linux 云工作区，Python、NumPy、SciPy、Matplotlib、Pillow、Chromium、Playwright、Node.js、GCC 和 FFmpeg 可用。各项目在 README 列出自己的依赖、运行命令、可复现范围及实测环境。并发上限含主会话共七个代理。评审以真实参与者和对应版本为准。

## 界面设计来源

专项任务 /root/designstudy 读取 Codex Designer 分支 feat/codex-wish-native，提交 8485e3bc873d5c6395afc0cfbcbae52560ca8ce3。SKILL.md、prompts/wish-mode-full.zh-CN.md、references/design-methodology.md、references/craft-patterns.md、references/delivery.md、references/prompts.md 与 examples/ 的五份设计规格是本批设计来源。用四种不同视觉结构比较用户的首屏操作。以实际桌面和小屏截图盲审，结合实际操作确认反馈，并独立记录视图与功能证据。

## 分波与验收

1. 汇集候选与替代、核查同期登记和历史相近项。在同一短事务取得唯一事件序号，核对远端之后发布负责人工作单。
2. 各负责人先为最易失败的假设留存 V0，随后实现完整 V1。在独立审查前固定实际代码版本。探索项目分别审查既有工作、实现和复现/反例。
3. 把可复现问题送回作者，实施 V2，依据参照差距做 V3 或后续轮次。评审人对修订重新验证并记录仍有的限制。
4. 主写者核对逐项目作品、证据、依赖和状态，按最新主分支重建仓库原有分类展示与索引。以远端回读确认登记、项目源文件和可体验产物。

## 增量避重的实际决定

首次筛选后，共同登记又接纳多批选题。排序集抽样已见 rank-measure--1369b9aa2b--p02，折叠析因补试已见 foldover-bench--f3af00c7--p01，均在首次登记前移出候选。P15 改选用异文见证与 Fitch 简约法枚举抄本传承树。Petri 网方向已有 token-reach 的有界可达 BFS，新题回答无界系统中的覆盖性并区分预算不足。

原拟的连续钉线成像可以从图片选出落钉并导出绕线表。实际阅读 threadprint/README.md 后确认已有相同工作流，P10 在登记前改为双斜切木皮嵌片设计。

第二次增量比较又发现 roast-phases、gauge-revision 和 omega-marking-tree 的已登记机制。为保留清楚的用途与算法差异，改选逐洞 Stableford 复算、调香母液称量和带下界最小费用流。最终候选池共有 22 项，其中 16 项获得登记、6 项留作备选。分两次正常快进提交，首次尝试遭非快进拒绝，重新读取增量并重算序号。

| 登记槽位 | 远端提交 | 有效事件序号 |
|---|---|---|
| P01–P04 | b5dcd83984ae6fe11475e5201cf843486d3c0cff | 1676–1679 |
| P05–P16 | 50f0ba150b267c74828cfa5c3298e92e7ab17587 | 1772–1783 |

首次登记与更新之间若有其他批次取得序号，以远端接纳顺序排列。独立代码分支的启动提交为 086854062414990800baecb237837528a885f79e。
