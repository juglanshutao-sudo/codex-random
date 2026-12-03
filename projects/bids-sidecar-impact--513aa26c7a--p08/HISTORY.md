# 开发记录

## V0 · 规范例 1

目标是验证从目录和实体筛选候选、逐键从上到下覆盖。新增 inheritance.py、两个空 BOLD 占位、根/局部 sidecar 和一份完整替换提案。运行 `python3 -B evidence/v0/check.py`，在两份采集上得到 TR 1→2、3→3，TE 均为 0.04，符合独立写定的字面预期。见 [原始输出](evidence/v0/output.txt) 与 [V0 哈希](evidence/v0/sha256.txt)。本阶段只验证核心继承，尚无通用入口、导出与异常处理。

## V1 · 可审版本

增加 impact.py CLI，提供按键筛选、扫描分类、同层冲突、两版证据、CSV/JSON 新目录导出；保留 V0 核心。命令 `python3 -B impact.py examples/raw task-rest_bold.json examples/proposal.json --out evidence/v1/example` 得到各 1 份变更与保护；对应目录已保存，可换用新的目标目录复现。[当次终端输出](evidence/v1/console.txt)

运行 `python3 -B verify.py` 完成 8 组端到端测试，覆盖重开两种导出、同层冲突、task/受试者/session 与衍生范围、来源回退、整对象替换、false/0/null/缺键、错误 JSON、重复导出保护。测试在临时目录建立独立反例，未使用 PyBIDS 作对照。代码、输入、测试和导出绑定至 [V1 SHA-256 清单](evidence/v1/sha256.txt)。冻结时独立审查尚未发生，下一阶段按审查实际问题复验。

## V2 · 零匹配与补零混写

首轮独立审查在 run-1 与 run-01 混用时得到三个 out_of_scope，管理员看不到具体原因。增加按祖先范围统计及数字索引拼写诊断，仍保留原始实体。改动前后对同一份三扫描夹具实测；之前 target_diagnostic 缺失，修订后列出唯一的 memory/sub-01 扫描和差异 run 1/01。独立环境实装 PyBIDS 0.22.0，在同一夹具比较 get_metadata 的结果。完整命令见 README V2。原有 8 组回归及审查探针（含同层冲突）均重新通过；所有对照为合成 raw 文件树。[原始输出](evidence/v2/before.txt) · [修订后与 PyBIDS](evidence/v2/after.txt) · [回归](evidence/v2/regression.txt)

V1 的清单针对历史提交 3f215186c8ae5312d52afbd70145a943fbd147af。V2 文件冻结以 evidence/v2/sha256.txt 为准。

## V3 · 路径改变后的继承范围

原程序默认修改前后候选相同，无法回答“把局部侧车移到上层，会多影响谁”。本轮增加 --move-to，每个扫描分别计算移动前后适用范围、同层冲突、有效值与来源。复用原来的键链和差异算法，CSV 新增后置候选、冲突转移及单边可解的来源证据。见 README 的移动案例及格式说明。程序不执行磁盘上的移动。

两个采集的原始例子中，仅改变目录和实体限定，就出现 1 次值变化和 1 次仅来源变化。试验实际复制并移动另一份树，逐条对齐新候选和完整链；两份树分别交给 PyBIDS 0.22.0，前后共四组有效值与预演一致。反例覆盖引入、修复、保留同层冲突；补零更名只影响正确标签的一个参与者；占用目标、目录越界、衍生目录、目标父目录缺失均退出 2。移动前后核对输入文件摘要，原 raw 始终保持一致。

复跑命令为 `python3 -B verify_move.py`；加 --pybids 启用第三方对照。另重跑 V0 规范例、原有 8 组、首轮审查探针及 V2 回归。[移动回归](evidence/v3/move-regression.txt) · [PyBIDS 对照](evidence/v3/pybids-move.txt) · [原回归](evidence/v3/regression.txt) · [当前清单](evidence/v3/sha256.txt)。V2 的清单和历史输出保留用于回溯。适用范围持续为 raw BOLD 的单侧车静态预演，未验证临床数据、多侧车事务或跨数据集移动。独立复验待审查方执行。
