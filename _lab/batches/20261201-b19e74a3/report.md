# 20261201-b19e74a3 · 批次交付

16 个独立项目通过独立验收。其中 4 项为可复现实验，8 项以公开工作流程、格式规范或具体用户问题为需求依据。类别覆盖艺术、游戏、实用软件、创作工具、AI 工作流、工程科研和基础系统。每项的 README 提供运行条件与步骤；浏览器作品可在项目目录启动本地 HTTP 服务后打开 index.html。

先试玩 **Tilt Orchard** 的第一关并打开倾斜预演，或在 **Ripple Plate** 改相位、冻结一帧并导出分色片。关注实验的读者可先看 **Delay Ladder** 的逐例误差，关注实用工具的读者可用 **Exposure Weights** 复算真实观测的 1,226 秒有效曝光。

| 槽位 | 项目与源码 | 类别 | 可核查的成果 | 状态与入口 |
|---|---|---|---|---|
| P01 | [Drift Null](../../../drift-null--b19e--p01/) | F | 比较振荡器线性漂移与二次漂移，分离 20 个精确有理数控制下的漂移消除和输入量化误差。 | V4 已验收 · [演示](../../../drift-null--b19e--p01/evidence/study/summary.csv) · [证据](../../../drift-null--b19e--p01/evidence/precision-sweep.csv) · [评审](../../../drift-null--b19e--p01/reviews/README.md) |
| P02 | [Rack Reuse](../../../rack-reuse--b19e--p02/) | G | 变长缓存的字节命中率会随热门对象大小和请求次序翻转。135 次原始运行和 45 次局部性试验保留了每组分母。 | V3 已验收 · [演示](../../../rack-reuse--b19e--p02/evidence/v1/summary.csv) · [证据](../../../rack-reuse--b19e--p02/evidence/locality.csv) · [评审](../../../rack-reuse--b19e--p02/reviews/README.md) |
| P03 | [Gibbs Margin](../../../gibbs-margin--b19e--p03/) | F | 对同一跃变比较过冲与边缘宽度，用连续域误差界核查网格可能漏掉的峰。 | V3 已验收 · [演示](../../../gibbs-margin--b19e--p03/evidence/step-response.png) · [证据](../../../gibbs-margin--b19e--p03/evidence/continuous.csv) · [评审](../../../gibbs-margin--b19e--p03/reviews/README.md) |
| P04 | [Delay Ladder](../../../delay-ladder--b19e--p04/) | F | 在原 36 个无源 RC 梯形电路设置上，双矩预测将最大绝对相对误差从 24.91% 降至 3.89%。 | V3 已验收 · [演示](../../../delay-ladder--b19e--p04/evidence/v1/result.png) · [证据](../../../delay-ladder--b19e--p04/evidence/v3/comparison.json) · [评审](../../../delay-ladder--b19e--p04/reviews/README.md) |
| P05 | [Exposure Weights](../../../exposure-weights--b19e--p05/) | C | 用公开 RXTE 摘录重算五个观测分箱的有效曝光，合计 1,226 秒，可追查每个缺段。 | V3 已验收 · [演示](../../../exposure-weights--b19e--p05/examples/rxte-report.json) · [证据](../../../exposure-weights--b19e--p05/evidence/rxte-gaps.json) · [评审](../../../exposure-weights--b19e--p05/reviews/README.md) |
| P06 | [Junction Log](../../../junction-log--b19e--p06/) | C | 复现 TI 的 623.5 °C 热电偶案例，保留冷端补偿过程，并把两种测量公差传播至温度上下界。 | V3 已验收 · [演示](../../../junction-log--b19e--p06/evidence/sample-audit.csv) · [证据](../../../junction-log--b19e--p06/evidence/ti-range.json) · [评审](../../../junction-log--b19e--p06/reviews/README.md) |
| P07 | [Coverage Joinery](../../../coverage-joinery--b19e--p07/) | C | 合并真实 GCC 覆盖分片，可逐行说明计数来源及去掉一个分片后失去的覆盖。 | V3 已验收 · [演示](../../../coverage-joinery--b19e--p07/evidence/v1/merged.info) · [证据](../../../coverage-joinery--b19e--p07/evidence/impact.txt) · [评审](../../../coverage-joinery--b19e--p07/reviews/README.md) |
| P08 | [Sky Sentence](../../../sky-sentence--b19e--p08/) | C | 重组多接收机卫星报告，分开缺页和校验错误，并保留厂商示例末页错误的原始字节。 | V3 已验收 · [演示](../../../sky-sentence--b19e--p08/evidence/v1-trimble.jsonl) · [证据](../../../sky-sentence--b19e--p08/evidence/v3-tagged.jsonl) · [评审](../../../sky-sentence--b19e--p08/reviews/README.md) |
| P09 | [Tilt Orchard](../../../tilt-orchard--b19e--p09/) | B | 在有限步数内同时倾斜多枚果实，预演每枚在哪一格停下，以及挡住它的是障碍还是另一枚果实。 | V3 已验收 · [演示](../../../tilt-orchard--b19e--p09/index.html) · [证据](../../../tilt-orchard--b19e--p09/evidence/v3-browser.txt) · [评审](../../../tilt-orchard--b19e--p09/reviews/README.md) |
| P10 | [Ripple Plate](../../../ripple-plate--b19e--p10/) | A | 调整相干波源相位，导出两张套准分色片。216 万像素重新合成与原图的最大通道误差为 1。 | V3 已验收 · [演示](../../../ripple-plate--b19e--p10/index.html) · [证据](../../../ripple-plate--b19e--p10/evidence/registered-films.zip) · [评审](../../../ripple-plate--b19e--p10/reviews/README.md) |
| P11 | [Score Step](../../../score-step--b19e--p11/) | E | 对外部示例的 63 对音符，固定基线找回 61 对，学习模型找回 59 对；每曲确认一对后找回 60 对。可追查人工校正如何改变路径。 | V3 已验收 · [演示](../../../score-step--b19e--p11/README.md) · [证据](../../../score-step--b19e--p11/evidence/v3/source-comparison.json) · [评审](../../../score-step--b19e--p11/reviews/README.md) |
| P12 | [Token Mill](../../../token-mill--b19e--p12/) | G | 编译词法规则并给出最短冲突词；示例 DFA 从 9 态缩至 5 态，导出表保留跳过动作与全部接受标签。 | V3 已验收 · [演示](../../../token-mill--b19e--p12/evidence/scan.json) · [证据](../../../token-mill--b19e--p12/evidence/compact-table.json) · [评审](../../../token-mill--b19e--p12/reviews/README.md) |
| P13 | [Bell Rota](../../../bell-rota--b19e--p13/) | D | 在双手及换铃时限内排出排练表，拥挤和弦延后 50 毫秒即可，49 毫秒仍有可复查的瓶颈。 | V3 已验收 · [演示](../../../bell-rota--b19e--p13/evidence/gallery.txt) · [证据](../../../bell-rota--b19e--p13/evidence/breath-boundary.json) · [评审](../../../bell-rota--b19e--p13/reviews/README.md) |
| P14 | [Causal Postmarks](../../../causal-postmarks--b19e--p14/) | G | 从异步日志重建因果先后及并发关系，检查快照切口并找出在途消息或孤立接收。 | V3 已验收 · [演示](../../../causal-postmarks--b19e--p14/evidence/compare-edit-read.json) · [证据](../../../causal-postmarks--b19e--p14/evidence/snapshot.json) · [评审](../../../causal-postmarks--b19e--p14/reviews/README.md) |
| P15 | [Statement Relay](../../../statement-relay--b19e--p15/) | C | 将跨月 OFX 更正追溯到原始分录，区分同号异账户、真正的循环与受循环影响的后继。 | V3 已验收 · [演示](../../../statement-relay--b19e--p15/evidence/trace-clean.txt) · [证据](../../../statement-relay--b19e--p15/evidence/trace-conflict.txt) · [评审](../../../statement-relay--b19e--p15/reviews/README.md) |
| P16 | [Bitter Rectangle](../../../bitter-rectangle--b19e--p16/) | B | 在六场苦角巧克力对局中验证必胜与必败局面，可沿证明树反查对手每种回应。 | V3 已验收 · [演示](../../../bitter-rectangle--b19e--p16/index.html) · [证据](../../../bitter-rectangle--b19e--p16/evidence/v3-browser.txt) · [评审](../../../bitter-rectangle--b19e--p16/reviews/README.md) |

## 组织与复现

主智能体使用 Linux 独立克隆和集成工作树，宿主并发上限为主智能体加 6 个子槽位。16 名项目负责人按槽位分波工作。四项研究分别由独立代理检查文献、方法、复现与反例，其余 12 项均有外部于项目实现的代理实际操作审查；同一代理在不同项目可以承担不同责任。主智能体也协助修正了部分项目，其检查未计入这些项目的独立签收。个人身份、运行命令、发现和复验版本见各项目评审页。[选题及验收约定](charter.md) · [干净检出验收记录](acceptance.md)

所有项目在共同登记分支提交 15bf115 后开发，登记序号 401—416，团队在非快进竞争后重新查重和分配序号。批次开发提交位于 batch/20261201-b19e74a3。每份 project.json 记录独立复验的代码提交与文件摘要。集成时在最新 main 上重建公共索引并核对留存项目。运行 `python _lab/batches/20261201-b19e74a3/verify.py` 可检查所有项目身份、证据路径、角色和源文件版本。[公共作品索引](../../catalog/README.md) · [共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-b19e74a3)

研究结论以各项目列明的数据、信号模型、电路和预算为边界。浏览器结果基于 Chromium 和移动视口仿真，电路及热电偶结果分别使用数值模型和已发表的台架数据。仓库内提供可本地操作的交付物。
