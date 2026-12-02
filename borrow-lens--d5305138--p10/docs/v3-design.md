# V3 · 为什么这个借用仍然活跃

设计冻结日期：2026-12-02。V1 已由 `/root/review_systems` 独立评审通过；V2 是无改动复核，不制造不存在的修正。V1 项目树 `868cd611feef635b63f042c3171fcbeb56cdca00`，源码 SHA256 `e42a5e03c829975f1bffc8da5e242e87da419375c7f8d7d0acd4cc110b27e416`；评审报告为 `docs/reviews/systems-v1.md`，24 条实际命令、6 个自写反例、33 项原测试均符合记录，findings=[]。

## 真实差距

V1 的 loop-conflict 报告给出 line 15 的 write、line 9 的借用和活跃点集，但读者必须自己追踪 n5→n6→n3，才知道 line 12 的下一次 use 经回边保持借用。独立评审提出了同一解释差距；这是 V3 的实质目标，不改变所有权规则。

## 冻结范围

为每个 BL004 借用冲突增加独立的 `why_live` 数据，默认文本报告直接显示引用名、最短节点路径和最终 use 源行；`--details` 展开路径指令。JSON 保存可读源位置与 branch 边。DOT 用带文字标签的虚线标出解释边，提供 `--dot-focus D001` 聚焦一个诊断；完整分析结果和退出码不受图聚焦影响。

NLL 的路径定义：从冲突点开始，在重新绑定该引用前，到达 `use ref`、`write ref` 或 `drop ref` 的路径。drop 是读后 kill，所以它可以是终点，不能穿过它继续解释旧 loan。借用创建即定义；在起点遇到同引用 rebind 也立即停止。只按 CFG 边数最短；并列按已有 successor 顺序（branch true、false）稳定选择。循环回边是普通 CFG 边，必须正确保留。

生产解释算法采用 BFS + predecessor map，时间 O(V+E)，空间 O(V)。不调用或改变固定点 liveness、抽象转移、具体执行或其独立图搜索。每个 `(conflict node, reference)` 结果可缓存；不同 loan 可共享同一引用的 future-use 路径，但 loan 身份仍单独记录。

**证据等级是静态语法解释**：`kind=syntactic_cfg_future_use`、`execution_witness=false`、`branch_feasibility=not_checked`、独立 schema `borrow-lens-liveness-explanation/v1`。不附实际输入，不承诺路径可以执行，也不是在已失败指令后继续运行的 trace。已有 W001 仍只表示 entry 到首次错误的具体执行。replay 必须拒绝把 why_live 对象作为 witness 输入。

Lexical 模式仍按绑定持续活跃；即使没有任何未来 use，也输出 `kind=lexical_binding`，不伪造 NLL 路径或改变词法基线。若 NLL 已报冲突却找不到 future-use，记录内部解释分歧并返回 4，不能静默编造路径。

## 验证协议

先为 loop 的缺失解释写 known-answer 失败探针，再实现：

1. 下一次 use 在循环回边上：精确路径应为 n5→n6→n3，2 条边。
2. 长短支路：BFS 必须选择较短路径；等长支路的选择保持确定。
3. rebind 杀死旧引用；drop 是终点；其他引用的重绑定不杀死当前引用；起点本身 use 允许 0 条边。
4. 无 use 的闭环、死块中的 use、仅经 rebind 才能到达的 use，均不能产生路径。
5. 常量 false 的语法分支仍允许出现在静态解释中，必须标注其可行性未验证；具体 witness 在错误处终止。
6. 独立枚举小 CFG 的所有简单路径，过滤 use-before-def 合法路径，比较生产结果的路径有效性、最短边数、终点及不存在路径的情形；不把 BFS 复制为测试 oracle。
7. 逐项比较保存的 V1 十场景语义结果、诊断身份、具体执行及旧 witness；新版仅增加解释字段，不改变 NLL/lexical 行为。
8. 用户自有输入→文本/JSON/聚焦 DOT 保存→重开→新旧 witness 重放；why_live 冒充 witness 必须被拒绝；预算耗尽仍保持 incomplete。
9. 版本升级至 1.1.0，重建后从隔离安装运行新解释功能；V1 证据和独立评审文件保留逐文件哈希。

新证据写 `evidence/v3/`；原 `evidence/` 的 V1 文件及 `docs/reviews/systems-v1*` 不覆盖。记录作者检查不等于独立审查；新版本完成后交同一独立评审复验。
