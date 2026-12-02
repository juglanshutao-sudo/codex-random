# P10 负责人报告 · V0/V1

**当前增量状态（1.1.0）**：V2 已由 `/root/review_systems` 独立评审 V1 并通过，findings=[]，如实记录为无改动复核。V3 最短 future-use 解释已实现并完成作者验证；新版本等待独立复验。完整新增文件、实际命令、前后差距和边界见 [v3-report.md](v3-report.md)。以下保留 V0/V1 阶段的历史报告，不把其当时的待审状态误作当前状态。

项目：20261202-d5305138-P10，借用路径镜。目录：`borrow-lens--d5305138--p10/`。负责人：`/root/p10`。日期：2026-12-02。状态：**implemented_pending_review**；V2 独立评审、V3 实质深化尚待完成。

## 交付内容

| 文件 | 实际能力 |
|---|---|
| `borrow_lens/model.py` | 严格语法、符号类型检查、源行列、命名基本块 CFG |
| `borrow_lens/analysis.py` | backward liveness 与 forward may 状态 worklist 固定点；loop 支持；诊断和 loan 点集 |
| `borrow_lens/interpreter.py` | 不导入静态分析模块；独立 future-use 图搜索、具体状态执行、输入枚举、循环闭包、预算和 witness 重放 |
| `borrow_lens/report.py` | 保守可能/实际见证等级分离，静态与具体首次错误交叉核验，JSON/text/DOT |
| `borrow_lens/__main__.py` / `pyproject.toml` | 可安装 CLI、用户文件或 stdin、参数与IO错误、保存保护、证据目录和重开 |
| `examples/*.own` | 8 个可编辑程序，覆盖 last-use、真实冲突、may-only、循环、move、drop、用户模板 |
| `tests/` | 33 项 unittest，包含 180 个固定种子 CFG 的两种模式对照 |
| `scripts/reproduce.py` | 重建命令日志、10 个命名场景、JSON/text报告、witness、重放和可选 Graphviz 图 |
| `README.md` / `docs/semantics.md` | 从用户自有输入到保存/修正/重放的完整流程；明确的语法与操作语义 |

没有改他人项目或共享文件，没有进行 Git 操作，没有派发子代理。Git 与最终远端版本绑定由根代理处理；本报告不把其他检查点当成最终被审代码版本。

## V0 与设计依据

先读三项一手参照（Rust Book borrowing、rustc-dev-guide MIR borrow check、Polonius loan rules）及 Polonius README，记录实际阅读范围、需求观察、推断与差距。先写 `docs/design.md`，再运行冻结词法基线。`python3 experiments/probe_v0.py` 实际退出 1，1 test / 1 failure，证据在 `evidence/v0-failure.txt`；反例是最后一次 shared use 后允许 mutable borrow。生产实现未为凑迭代故意引入退化。

## 实际命令与结果

以下命令从项目根运行；机器可读完整命令清单在 `evidence/commands.json`。

| 命令 | 实际结果 |
|---|---|
| `python3 -m unittest discover -s tests -v` | 33 tests，全部通过；180 个生成 CFG 在两个 lifetime 模式下对照 |
| `python3 scripts/reproduce.py` | exit 0；重建 10 个命名场景、保存和重放证据 |
| `python3 -m borrow_lens analyze examples/last_use.own --details` | exit 0；0 静态冲突，8 个执行状态 |
| 同上加 `--lifetime lexical` | exit 1；3 条保守诊断，1 个具体首次错误 witness |
| `python3 -m borrow_lens analyze examples/may_only.own` | exit 1；1 条 static may，0 witness，2/2 输入完整执行，12 个状态 |
| `python3 -m borrow_lens analyze examples/loop_conflict.own` | exit 1；1 条 BL004，stop=false 的具体执行 witness，两个输入合计12状态 |
| `python3 -m borrow_lens analyze examples/safe_cycle.own` | exit 0；1 个完整重复状态循环，安全闭包不等于终止 |
| 同上加 `--max-steps 1` | exit 3；inconclusive，complete=false，无无错/不可达声明 |
| `python3 -m borrow_lens analyze examples/loop_conflict.own --format json --output evidence/exported-report.json --dot evidence/loop-conflict.dot --witness-dir evidence/witnesses --force` | exit 1；报告、DOT、独立 witness 实际写出 |
| `python3 -m borrow_lens replay examples/loop_conflict.own evidence/witnesses/W001.json --format json` | exit 0；重新计算并核对路径/错误，结果 `evidence/replayed.json` |
| `dot -Tpng evidence/loop-conflict.dot -o evidence/loop-conflict.png` | exit 0；实际 PNG 已打开自查 |
| `python3 scripts/check_install.py` | exit 0；内部执行 pip 的 no-index/no-build-isolation/no-deps/no-cache-dir 安装到临时目录，确认 import 路径和所有安装源码哈希，再从隔离 cwd 运行已安装 borrow-lens 成功；`evidence/install.json` |

安装检查由标准库 tempfile/subprocess 驱动，临时安装目录随后清理；没有把依赖目录、构建缓存或虚拟环境作为交付物。运行期无第三方依赖。Graphviz 只用于可选图形预览。

## 有效结论

V1 在已定义的 IR 上实现了所有权与借用检查的完整操作流程。known-answer 例明确展示 NLL 与词法基线的差别。分支相关性例保留 static may，具体执行未被伪造成错误见证。循环例由固定点保留 reader 的活跃性，独立解释器找到实际 stop=false 的错误路径并可重放。测试中所有具体首次错误均被静态结果覆盖；没有将有限测试提升为普遍正确性证明。

用户自有输入流程不是固定演示捷径：CLI 测试在临时文件中写入独立的 parcel/inbox 程序，导出 JSON/DOT/witness、重开、replay，再修改源文件验证哈希拒绝。已覆盖无效UTF-8、错误语法、重复/未知输入、已有输出保护、深层或无效JSON、witness路径/模式/输入篡改。

## 已知边界与未完成状态

- 这不是完整 Rust 编译器，不声称兼容 rustc 或实现 Polonius。无函数、字段、reborrow、region 泛型、析构、unsafe 或并发。
- NLL 活跃性按语法 CFG 的 future-use 定义，不按具体 bool 路径精化；这同时是静态和独立解释器的明确语义。
- may 状态丢失字段/分支相关关系，并继续分析错误之后的路径；解释器每输入只确认首次错误。没有 witness 不自动证明该诊断不可达。
- 预算不足的具体探索保持 incomplete；闭合有限状态循环只证明该模型安全，不证明终止。
- parser/CFG 为两实现共享依赖；图搜索 liveness 和具体转移独立。尚无形式化机器证明。
- 仅 Linux / Python 3.12.16 实测；声明最低Python3.10依语法兼容性，未在所有OS/Python版本运行。
- 图是 Graphviz 程序渲染并由作者查看；未运行浏览器，也没有独立视觉审查。
- V2 必须由实际独立评审检查，作者未自签。当前不是批次最终完整交付状态。

## 实质 V3 建议

当前循环诊断显示借用源和活跃点集，但使用者仍需自己沿 CFG 寻找维持它的后续 use。建议实现并验证最短 use-before-def 路径解释：给出 conflict→back-edge→next-use 的节点和源行，在 text/JSON/DOT 中显示；同时明确它只是语法 liveness 证据，不是新的具体执行证人。该功能直接缩小参照文档中“最后一次使用为何重要”的解释差距，属于算法与可用性深化，不是文档改版或装饰。

收到独立 V2 发现后优先修复影响语义、证据等级或用户流程的真实问题，再以实际证据决定 V3。
