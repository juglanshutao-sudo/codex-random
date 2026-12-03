# 开发记录

## V0 · 规范例 1

目标是验证从目录和实体筛选候选、逐键从上到下覆盖。新增 inheritance.py、两个空 BOLD 占位、根/局部 sidecar 和一份完整替换提案。运行 `python3 -B evidence/v0/check.py`，在两份采集上得到 TR 1→2、3→3，TE 均为 0.04，符合独立写定的字面预期。见 [原始输出](evidence/v0/output.txt) 与 [V0 哈希](evidence/v0/sha256.txt)。本阶段只验证核心继承，尚无通用入口、导出与异常处理。

## V1 · 可审版本

增加 impact.py CLI，提供按键筛选、扫描分类、同层冲突、两版证据、CSV/JSON 新目录导出；保留 V0 核心。命令 `python3 -B impact.py examples/raw task-rest_bold.json examples/proposal.json --out evidence/v1/example` 得到各 1 份变更与保护；对应目录已保存，可换用新的目标目录复现。[当次终端输出](evidence/v1/console.txt)

运行 `python3 -B verify.py` 完成 8 组端到端测试，覆盖重开两种导出、同层冲突、task/受试者/session 与衍生范围、来源回退、整对象替换、false/0/null/缺键、错误 JSON、重复导出保护。测试在临时目录建立独立反例，未使用 PyBIDS 作对照。代码、输入、测试和导出绑定至 [V1 SHA-256 清单](evidence/v1/sha256.txt)。冻结时独立审查尚未发生，下一阶段按审查实际问题复验。

## V2 · 零匹配与补零混写

首轮独立审查在 run-1 与 run-01 混用时得到三个 out_of_scope，管理员看不到具体原因。增加按祖先范围统计及数字索引拼写诊断，仍保留原始实体。改动前后对同一份三扫描夹具实测；之前 target_diagnostic 缺失，修订后列出唯一的 memory/sub-01 扫描和差异 run 1/01。独立环境实装 PyBIDS 0.22.0，在同一夹具比较 get_metadata 的结果。完整命令见 README V2。原有 8 组回归及审查探针（含同层冲突）均重新通过；所有对照为合成 raw 文件树。[原始输出](evidence/v2/before.txt) · [修订后与 PyBIDS](evidence/v2/after.txt) · [回归](evidence/v2/regression.txt)

V1 的清单针对历史提交 3f215186c8ae5312d52afbd70145a943fbd147af。V2 文件冻结以 evidence/v2/sha256.txt 为准。
