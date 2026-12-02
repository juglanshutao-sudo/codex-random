# P10 独立系统评审 · systems-v1

## 结论与版本绑定

**Verdict: `pass`。** 在该项目声明的自定义所有权 IR 范围内，未发现需要阻断交付的实质问题。此结论基于实际 CLI、保存后重新读取、独立语义反例、离线安装及源码检查；不代表 Rust 编译器兼容性证明。

- Reviewer：`/root/review_systems`，本批次独立普通软件评审，角色 `ordinary`。
- Implementation participation：`false`。未参与生产实现；未修改生产代码、作者证据、共享索引或 Git 状态。
- 精确提交：`1477b35cd0c3319b8ad5aa85ffd20f9439a65a70`。
- 项目树：`868cd611feef635b63f042c3171fcbeb56cdca00`。
- reviewed_source_sha256：`e42a5e03c829975f1bffc8da5e242e87da419375c7f8d7d0acd4cc110b27e416`。
- 运行 `source_manifest.py` 核对以上绑定，59 个非评审/非记账文件的工作区 SHA-256 逐项与冻结清单一致；证据见 [source-binding.json](systems-v1-evidence/source-binding.json)。所有结论绑定此提交，不绑定浮动 HEAD。

## 可检出的等价提交

根代理提供的远端版本标识为 `ddd10428c8d7a42657bc450044866d9b9a3cea34`。本评审再次通过 `source_manifest.py` 独立重算该提交：本项目 tree 和 source_sha256 与原冻结提交完全相同，见 [remote-source-binding.json](systems-v1-evidence/remote-source-binding.json)。因此可用该等价版本复现本评审；远端发布状态由根代理负责确认，本评审不宣称执行过 push。

## 先看输出的盲读记录

在 README、design 与美学理由之前，实际用 `view_image` 打开 `evidence/loop-conflict.png`。CFG 的节点号、源行、指令和 live 集可读；红色 write 节点能够追到具体行，循环回边清晰，图例明确区分 witnessed 与 static may。长 live 列表稍密但未裁切。图本身不能证明证人可回放，因此后续另跑 CLI。完整原始记录见 [blind-visual-notes.txt](systems-v1-evidence/blind-visual-notes.txt)。随后阅读 README、设计、语义、研究说明及 parser/analysis/interpreter/report/CLI 和两组测试源码。该 PNG 是程序渲染，未做浏览器验收。

## 实际操作与结果

可从本目录运行：

```bash
python -B docs/reviews/systems-v1-evidence/reproduce_review.py
```

该独立脚本保留每条实际命令、cwd、预期及实际退出码、stdout/stderr；完整列表见 [commands.json](systems-v1-evidence/commands.json)。共执行 24 条命令，所有断言通过。除隔离的安装副本外，CLI 直接运行冻结项目源码，全部输出写入本评审证据目录。

| 检查 | 实际结果 | 原始证据 |
| --- | --- | --- |
| `--help`、`last_use.own --details` 与词法基线 | 免安装入口可用；NLL 为 0、词法为 1 | `help.*`、`last-use.*`、`lexical.*` |
| `may_only.own` | `static_may_only`、完整检查、0 witness，未冒充可达错误 | `may-only.stdout.txt` |
| `loop_conflict.own --input stop=false` | 真实 `BL004` 证人，输入范围明确为 slice | `loop-witness.stdout.txt` |
| `safe_cycle.own --max-steps 1` 与默认预算 | 前者返回 3/inconclusive；后者完整闭合循环且不声称终止 | `budget.*`、`closed-cycle.*` |
| 自写 parcel 移动后使用程序 | 退出 1，同时成功导出 JSON、DOT、独立 witness | `run/parcel.own`、`run/parcel-report.json`、`run/parcel.dot` |
| 重开并 replay | 退出 0/verified，重新计算 trace | `run/replayed.json`、`reopen-replay.*` |
| 注释改变源哈希、篡改 node_path | 分别返回 2；旧证据明确提示 hash differs | `stale-witness.*`、`tampered-witness.*` |
| 源覆盖、已有导出覆盖、未声明符号 | 均返回 2；原文件字节保持不变；语法错误给源位置 | `source-clobber.*`、`export-clobber.*`、`invalid-source.*` |
| 现有 unittest | 33 个测试通过，包括固定 seed 的 180 个小程序双实现对照 | `unit-tests.stderr.txt` |
| 从隔离精确副本 `pip install --no-build-isolation --no-deps --no-compile --target ...` | 安装成功；切换 cwd 后运行已安装命令的 help 和 last-use 均返回 0 | `offline-install.*`、`installed-help.*`、`installed-analysis.*` |

上表 `*` 文件均位于 `systems-v1-evidence/`。脚本为每个命令保存完整输出，不仅保存通过计数。

## 独立语义反例与代码判断

评审自写了六个与作者示例不同的输入，保存在 `run/*.own`：

1. **不可达 use / 语法可达但具体不取的 use**：在 return 后另立死块，`write x` 被接受；把后续 use 放到常量 false 的一个语法分支，`write x` 被确认为 BL004。这准确检验语义是 syntactic-CFG future-use，而不是实际 trace 后缀，也不是扫描所有源码中的 use。
2. **重新绑定**：r 从 x 的可变借用改绑到 y，随后写 x、写 r、释放 r/y、将 x 移入 y，全部接受。重新绑定释放的是自己的旧 loan。
3. **移动**：后面还 use r 时移动 x 被拒；r 最后一次 use 后再移动 x 被接受。
4. **drop(ref)**：write x 后仍需 drop r 时被拒；显式 drop 自身是一次 use。

对应结果见 [assertions.json](systems-v1-evidence/assertions.json) 与同名 stdout 日志。源码方面，`analysis.py` 使用向后 worklist 与 may-state 合流，结束后才诊断；`interpreter.py` 不导入 analysis，而用 use-before-redefinition 图搜索和具体执行。布尔输入仅约束执行，静态 CFG 未被悄悄裁剪。`report.py` 区分 static、confirmed、观察到但未保存的证据；预算耗尽在未见错误时返回 inconclusive。`replay` 校验源哈希、输入、执行节点序列和首次错误，并重算 trace。共享 parser/CFG 是两实现共同依赖，本次也检查其显式 terminator、目标标签、源行列与类型限制。

## Findings

`findings = []`。没有为了填报告制造问题。修正负责人及待复验项：无。

## V3 的有据建议与比较差距

现有 loop 报告会给出借用来源、当前冲突和 active 节点集，但没有单独给出“从当前点经回边到哪次 use”的路径；`loop-witness.stdout.txt` 可直接观察这个解释层差距。建议作者 `/root/p10` 在 V3 增加 **why-live use-path**，明确它是语法 CFG 的 future-use 依据，与真实错误执行 witness 分开。这是解释能力深化，不是本版正确性阻断项。验收应包含上述常量 false 分支反例，防止把语法 use-path 标成具体执行路径。

未运行 rustc/Polonius 进行外部兼容对照，项目也没有声称这种兼容。180 个生成程序和本次六个反例不是形式证明；shared parser/CFG 仍是共同依赖。实测仅当前 Linux / Python 3.12.16，未验证 Python 3.10 或其他平台。没有跨函数、reborrow、字段拆借或真实 Rust 内存模型的结论。
