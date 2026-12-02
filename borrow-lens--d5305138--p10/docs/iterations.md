# 实质阶段记录

## V0 · 核心语义探针（完成）

- 目标：检验词法作用域基线是否会错误拒绝最后一次共享引用使用后的独占借用。
- 先决工作：实际阅读 COMMON/P10、根说明书相关 0–15 条、Designer 方法及三项一手参照；先写 design.md，再写冻结探针。
- 实际变化：独立 `experiments/probe_v0.py` 微型词法基线与一条 known-answer 测试。没有先写生产实现再故意破坏它。
- 验证：`python3 experiments/probe_v0.py` 退出 1；1 test / 1 failure；原始输出 `evidence/v0-failure.txt`。
- 结论：词法基线被该反例否定，生产工具必须计算后续使用的 CFG liveness。V0 不是成品，也不是算法新颖性实验。

## V1 · 完整 CLI 和两套语义实现（完成，待独立审查）

- 目标：把输入、错误、分析、证据保存/重开和解释器对照连成完整流程，防止把 may 报警包装成可执行路径。
- 实际变化：严格 parser/CFG、owner/ref/布尔控制 IR、向后 liveness 固定点、向前所有权/引用集合固定点、源位置诊断、loan 点集、独立图搜索生命周期+具体解释器、布尔输入枚举、重复状态闭包、预算结果、JSON/text/DOT 导出、源哈希 witness 重放、no-clobber 文件保存、标准 Python 包入口。
- 实现中的风险处理：没有采用截断 trace 的最后使用作为生命周期（会产生伪证据）；定义语法 CFG 生命周期，由两种不同算法分别计算。重放不信任保存的 trace；JSON 字段类型/深度异常返回输入错误。
- 实际验证：33 项 unittest 通过；其中 180 个固定种子分支/循环程序在 NLL、lexical 两种模式下与独立执行对照；10 个命名证据场景；用户自有临时文件→导出→重开→重放→源修改拒绝；离线安装后在隔离目录运行已安装 CLI。命令/结果见 evidence/commands.json、unittest.txt、summary.json、install.json。
- 表达验证：Graphviz 实际渲染 loop-conflict.png，作者实际打开检查了节点、源行、true/false 边、循环回边和冲突色。是图渲染自查，不是浏览器测试或独立视觉审查。
- 剩余问题：独立审查尚未发生；CFG NLL 与 Rust 的差距明确保留。诊断能显示 loan 来源和活跃点，但尚不能直接打印“通过哪条 use-path 保持活跃”。

## V2 · 独立审查后无改动复核（完成）

- 记录类型：无改动复核，不是代码修正。
- 实际评审者：`/root/review_systems`；没有参与实现。报告为 `docs/reviews/systems-v1.md/.json`，作者已实际读取报告、证据范围与版本绑定。
- 绑定版本：提交 `1477b35cd0c3319b8ad5aa85ffd20f9439a65a70`，远端等价提交 `ddd10428c8d7a42657bc450044866d9b9a3cea34`；项目树 `868cd611feef635b63f042c3171fcbeb56cdca00`；源码 SHA256 `e42a5e03c829975f1bffc8da5e242e87da419375c7f8d7d0acd4cc110b27e416`。
- 结果：verdict=`pass`，findings=[]；24 条实际命令、6 个自写语义反例、33 项原测试、保存重开和隔离安装。没有应当伪造出来的修正或复验事项，V1 源码保持原样进入下一阶段。
- 新版边界：这一独立通过只覆盖上述 V1 源码；不自动为之后的 V3 代码签发结论。评审与作者均指出 why-live 路径的解释差距，作为 V3 目标。

## V3 · 最短 future-use 解释（实现完成，待独立复验）

- 目标：解决真实 loop 报告中需要手动追溯“n5 经 n6 回到 n3 的下一次 use”的解释差距。先冻结 `docs/v3-design.md` 并运行缺失 why_live 的 known-answer 测试，实际失败保存在 `evidence/v3/red-tests.txt`。
- 实质变化：新增 `explanations.py` 的 BFS 最短 use-before-rebind 路径；BL004 的独立 `why_live` schema、源行/边/目标 use；默认文本路径、details 指令展开、带标签的 DOT 虚线与 `--dot-focus`。词法模式解释绑定存续，不伪造 NLL 路径。增加明确防混淆字段和内部解释分歧检查。包升级 1.1.0，原 parser/具体解释器语义没有改动。
- 验证：48 项测试通过；独立枚举 96 CFG / 8,504 简单路径前缀 / 1,920 查询，990 个有路径、930 个无路径，存在性/有效性/最短性均匹配；原 180 CFG 双实现对照继续通过。13 个 CLI 场景、十份 V1 语义与完整具体 trace 一致；新旧 witness 重放成功，why_live 冒充 witness 被拒；budget 仍为 incomplete/inconclusive。
- 产品变化：循环例明确输出 n5→n6→n3、2 边、line 12 `use reader`；常量 false 分支保留纯语法解释；may-only 借用例有解释但 0 个实际 witness。三张实际 Graphviz 图均已打开作者自查。对照在 `evidence/v3/before-after.json`。
- 保存和安装：全量新证据在 `evidence/v3/`；33 个 V1 生产证据文件逐 SHA 不变。评审文件只观察不写入，授权评审补充不被恢复或覆盖。源码运行前后哈希一致；离线重建并从隔离安装运行 1.1.0 的 why-live 与 DOT 聚焦成功。
- 剩余：需 `/root/review_systems` 对冻结新版本独立复验。当前只宣称实现与作者验证完成，不能把 V1 pass 当作 V3 pass；未宣称 Rust/Polonius 兼容或形式证明。
