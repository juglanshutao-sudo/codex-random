# P10 独立最终复验 · systems-v3

## 结论与身份

**Verdict: `pass`。** 新版最短 why-live 解释通过独立距离核算、旧语义对照、实际CLI导出/回放和安装验证；未发现实质问题。V1的systems-v1历史报告保留，本报告重新绑定V3源码。

- Reviewer：`/root/review_systems`，角色 `ordinary`，`implementation_participation=false`。
- reviewed_commit：`232a981f5040e809bd32fcb35ebc4169e627021e`。
- reviewed_tree：`7b0cfde81803229d65e8dd61578a4b774d635ae9`。
- reviewed_source_sha256：`8a207bf19f62859907a38a7948f522075de287a1ed9b63a75416dcb200b22b3b`。
- 通过批次source_manifest.py重算canonical清单，所有当前来源文件逐字节与固定提交一致，证据 `systems-v3-evidence/source-binding.json`。未修改生产源码、旧评审或Git。根代理随后提供远端提交 `3d52f04c32a92bd41324b67fe8599c7467603468`；本评审独立重算该提交的完整项目tree和canonical来源摘要，与本地冻结完全相同，见 `remote-source-binding.json`。本报告不代替根代理的发布检查。

## 视觉先读与代码范围

在新版说明之前，实际打开新版loop-conflict、syntactic-future、why-live-may三张PNG。青色虚线的语法路径、带框next-use节点与红色witness/黄色may节点明显分开，图例直接声明 syntax / NOT execution；回边和不可能的布尔分支仍可读。观察保存在 `blind-visual-notes.txt`，这些是程序图，不是浏览器截图。

阅读新版README、explanations.py、analysis接入点、report文本/DOT与CLI、why-live测试；同时与前轮哈希清单核对变更。`model.py` 和 `interpreter.py` 的来源字节未变；新BFS只装饰BL004，不决定原liveness。词法模式明确返回lexical_binding和空路径；未找到NLL解释时向上报告内部不一致，没有制造假路径。`report.py`继续单独记录执行证人，图高亮选择只影响呈现。来源差异见 `source-delta.json`。

## 实际复验和证据

独立脚本：`python -B docs/reviews/systems-v3-evidence/recheck.py`。19条命令的完整argv、cwd、退出码、stdout/stderr见 `commands.json`；每项均符合预期。

| 操作 | 结果 |
| --- | --- |
| 前轮六个自写输入：不可达use、常量false语法future、rebind/move、活借用时move、last-use后move、drop是use | 去掉新增解释字段和版本号后，**整个旧JSON语义/trace与前轮原输出精确相等** |
| 重开前轮parcel witness | exit0，旧证据可验证，源哈希语义未变 |
| loop / syntactic_future / why_live_may / last_use实际JSON、DOT、witness导出 | 符合原0/1退出；loop最短路径[5,6,3]共2边；may-only无具体witness |
| 单独把why_live对象交给replay | exit2，解释schema不能被当成执行证人 |
| 重开新版loop witness | exit0，实际错误trace重新执行 |
| 不存在的DOT focus | exit2，没有产生错误目标图 |
| loop --max-steps1 | 虽有完整静态解释仍exit3/inconclusive，不宣称具体安全 |
| lexical last_use | 说明绑定活跃，node_path为空，不伪造未来use |
| 既有完整unittest | **48 tests / 1.225s / OK** |
| 隔离源码副本离线安装1.1.0、切换cwd运行安装入口并导出聚焦DOT | 安装成功，已安装命令给出why-live；构建/安装副本已清理 |

### 独立最短性核算

评审新增seed102323，生成48个含branch、loop、use/write/drop、同ref rebind及其他ref借用的8块CFG。没有复用作者BFS或作者枚举oracle，而是求解最短距离方程：目标use/write/drop距离0，同ref rebind为不可通过的无穷距离，其余节点距离为1+后继最小距离，迭代到稳定。

对每个节点和两个ref共 **1536次查询**，比较是否存在路径、路径最短边数、边确属CFG、末节点确为使用、内部没有goal/rebind且没有重复点。全部一致，完整生成输入和计数保留在 `distance-oracle.json`。这独立检验循环、drop先读后kill、rebind截断和不可达用例，而不只复述作者通过数。

新增说明仍明确 `execution_witness=false`、`branch_feasibility=not_checked`；常量false分支的true边可以解释语法liveness，实际证人在之前的错误点停止。静态路径不被当作错误后的真实执行续篇。

## Findings、关闭项与限制

`findings=[]`。前轮没有需要修正的finding；此前有据V3建议“为何仍活跃的语法use-path解释”现已完成且独立验证。无需作者再次修改，未把旧pass自动沿用。

这仍是自定义有限所有权IR，不是Rust/Polonius兼容性验证。1536次新查询与48项测试是有限证据，不是所有CFG的形式证明。仅当前Linux/Python3.12实测；可选Graphviz图的精确语义由DOT/JSON核对，无浏览器声明。原最大输入与搜索预算限制保持。
