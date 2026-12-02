# P10 · V2 记录与 V3 负责人报告

日期：2026-12-02。负责人：`/root/p10`。工具版本：**1.1.0**。状态：V2 独立审查完成；V3 实现和作者验证完成，**待同一独立评审复验新版本**。

## V2 是无改动复核

已实际读取 `docs/reviews/systems-v1.md/.json`。独立评审 `/root/review_systems` 未参与实现，verdict=pass、findings=[]；记录包含 24 条实际命令、6 个自写语义反例、33 个原测试、保存重开和隔离安装。绑定项目树 `868cd611feef635b63f042c3171fcbeb56cdca00`、源码 SHA256 `e42a5e03c829975f1bffc8da5e242e87da419375c7f8d7d0acd4cc110b27e416`，远端等价提交为 `ddd10428c8d7a42657bc450044866d9b9a3cea34`。

没有制造不存在的缺陷，也没有为了 V2 阶段改坏再修好代码。这个独立结论只覆盖 V1，不能替新代码签发通过。

## 实质 V3：把未来使用路径展示出来

V1 的循环报告给出借用来源、write 冲突、live 集和执行 witness；读者还需自己沿 CFG 找下一次 use。独立评审也实际指出了这项解释差距。V3 在原有语义之后增加解释层：

| 位置 | 实际变化与目的 |
|---|---|
| `borrow_lens/explanations.py` | BFS 求最短 use-before-rebind 路径；缓存重复 `(node,ref)` 查询，不参与 liveness/转移判定 |
| `borrow_lens/analysis.py` | 给 BL004 增加独立 why_live 字段，若 NLL 冲突无路径则记录内部解释分歧 |
| `borrow_lens/report.py` | 默认文本给路径及下一次 use；JSON 记录源位置/边；DOT 用明确标签、虚线和双边框区分静态解释 |
| `borrow_lens/__main__.py` | `--dot-focus D001` 选择图中解释，不过滤分析或改退出码；无效聚焦返回错误且不写文件 |
| `examples/syntactic_future.own` / `why_live_may.own` | 让用户自己验证不可行 bool 支路仍可作语法解释，以及有解释不等于有具体 witness |
| `tests/path_oracle.py` / `test_why_live.py` | 独立枚举所有简单图前缀后过滤合法 first-use 路径，与 BFS 检查存在性、有效性、最短性及语义兼容 |
| `scripts/reproduce_v3.py` / `check_install.py` | 新证据专门写 v3 目录；原生产证据 SHA 保护；源码运行前后绑定；隔离安装核验新功能 |

包升级为 1.1.0；report/witness 的原 schema 保留，报告只增加字段。IR 本身仍为 1.0；parser、具体状态转移和解释器的独立 future-use 搜索没有改动。

## 前后差距的实际结果

同一 `examples/loop_conflict.own`：

| 观察 | V1 | V3 |
|---|---|---|
| 当前冲突 | line 15 的 write buffer | 相同 |
| 借用来源 | line 9 的 borrow reader | 相同 |
| 为什么仍活跃 | 用户自行沿 CFG 查找 | 明确 n5(line 15)→n6(line 16)→n3(line 12)，最短 2 条边 |
| 下一次使用 | 需手工定位 | line 12 `use reader` |
| 具体错误 witness | stop=false，entry 到 n5 停止 | 与 V1 的完整 witness 对象一致 |
| 图中表达 | 冲突着色与普通 CFG 边 | 回边解释为带 why-live 标签的青色虚线；目标 use 双边框 |

机器对照为 `evidence/v3/before-after.json`。`evidence/v3/loop-conflict.png`、`syntactic-future.png`、`why-live-may.png` 已实际由 Graphviz 渲染并用图片工具打开检查。循环回边、分支标签、目标 use 与证据图例可见，没有把它们称作浏览器截图或独立视觉验收。

## 语义与证据不混淆

- NLL 路径只按语法 CFG 和同引用 use/kill 条件解释活跃性。常量 false 条件的 true 边仍可出现，字段明确写 `branch_feasibility=not_checked`。
- 解释采用 `borrow-lens-liveness-explanation/v1`，`execution_witness=false`，不带具体输入。它不是在失败的 write 后继续执行出来的路径。
- 同引用 borrow 重绑定会停止旧路径；drop(ref) 先使用后杀死，所以可作目标而不能穿过；起点已经是 use 时可为零边。
- 最短按 CFG 边数，等长按既有 successor 顺序确定。循环回边不会因源行号较早而被丢弃。
- Lexical 模式保持绑定到 drop/rebind/scope exit 的语义，显示 binding 原因，不伪造 future-use。
- 静态解释完整不能弥补具体执行预算不足：loop 的 `--max-steps 1` 仍返回 3/inconclusive，0 witness。
- 独立 replay 拒绝解释 schema；原新 witness 都仍能实际重放。

## 实际命令与验证

从项目根运行，完整实际 argv/退出码在 `evidence/v3/commands.json`。

| 命令 / 操作 | 结果 |
|---|---|
| 新功能初始 known-answer 测试 | 真正失败：BL004 缺少 why_live；`evidence/v3/red-tests.txt`，发生在实现前 |
| `python3 -B -m unittest discover -s tests -v` | **48 项通过**，含原 180 CFG 的双模式对照 |
| `python3 -B scripts/validate_explanations.py` | **96 CFG / 8,504 简单前缀 / 1,920 查询**：990 有路径、930 无路径，结果均匹配；最大被测最短路径 7 条边 |
| `python3 -B scripts/reproduce.py` | exit 0；**13 个实际 CLI 场景**，10 份 V1 静态语义/具体 trace 精确相等 |
| `python3 -B scripts/check_install.py --evidence-dir evidence/v3` | 离线安装成功；安装源文件哈希相等；从隔离 cwd 运行已安装 1.1.0 的接受例、why-live 和 DOT 聚焦成功 |
| analyze loop + JSON/DOT/独立 witness 保存 | exit 1，文件实际写出；这个 1 是错误程序的预期结果 |
| replay 新 witness / V1 旧 witness | 均 exit 0/verified，重新计算执行 |
| replay `evidence/v3/explanation-only.json` | exit 2，拒绝非 witness schema |
| Graphviz 渲染三个聚焦 DOT | 均 exit 0，PNG 已实际打开作者自查 |

独立枚举不是生产 BFS 的复制品：先深度枚举所有不重复节点的图前缀，再过滤终点是目标 ref 的首次 use/write/drop、内部不含该 ref 的 use 或 rebind 的路径，取最短边数与生产结果比较。有限图中最短路径无需重复节点。这一检查覆盖所生成的 96 个小 CFG；不把它称为所有可能程序的机器证明。

## 原证据保留与源码绑定

`evidence/v3/source-manifest.json` 保存执行源码、测试、脚本和 IR 输入的 SHA256，检查实际证据运行前后没有变化。原 **33 个 V1 生产证据文件**逐字节哈希不变，结果在 `v1-preservation.json`。V3 新输出均在 `evidence/v3/`；历史 V1 raw reports 和 witness 保留用于兼容比较。

评审文件不是作者可恢复的快照。根代理告知 reviewer 会补充远端等价绑定和清理临时安装副本，因此本次只记录评审路径的前后观察，不对授权评审补充作恢复/覆盖。当前运行前后相对清单未观察到变更，但不作“评审全程没变”的额外声明。作者未编辑 systems-v1 报告或其证据。

root 负责最终 Git 保存、规范源码绑定和独立评审派发；本报告不虚构新版 commit 或独立通过。

## 剩余边界与下一步

V3 只增加本 IR 的解释能力。没有 Rust 兼容、跨函数/字段/reborrow、真实内存或 Polonius 的新承诺。解释路径可能含不可执行分支；它的最短性不等于用户操作最少或真实执行最短。共享 parser/CFG 仍是各实现共同依赖。仅当前 Linux/Python 3.12.16 实测。

需要 `/root/review_systems` 针对冻结 1.1.0 源码重新查看图、执行自有路径/kill/短路反例、重开导出和验证证据等级。若该独立复验发现实质问题，再由负责人修复后回交，不自签最终通过。
