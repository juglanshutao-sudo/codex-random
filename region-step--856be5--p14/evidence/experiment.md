# 宏步实验记录

## V0 开跑前的判据

两条迁移同时遇到同一事件时，按“取第一条”或“始终取文档序最先者”会漏掉合法工作。先用三个手列配置验证候选集筛选，不引入 XML、队列或动作。左右区域各退出自己的叶时，应留下两条；先选到父级退出整个并行状态，后选到右侧子迁移，两者共用右叶退出集，只留下子迁移；不相关的两个源都要退出整个并行状态时，先选到的一条胜出。三个用例必须全部吻合，才能进入 XML 实现。

## V1 开跑前的判据

以文档顺序和事件序列为仅有的变量。模型使用两条独立的素材准备分支：两边都在 go 后迁移，进入动作投递的消息要等所有进入结束。一次 advance 时，若父迁移和后方的子迁移冲突，抑制父迁移；abort 则应完整退出两个区域。另测初始化时 raise 两个事件后先执行无事件迁移，保留 FIFO；最后一个区域结束时先有区域完成，再有并行完成。无限无事件重入须在调用方预算耗尽时显示未执行的选择和配置。任何一项与手列期望不符，即为失败。验证使用 Python 标准库和离线模型。W3C 的抽象测试只转换 conf 测试夹具，带计时器/数据模型的原始用例独立标记超范围。

## 2026-12-03 参照核读

| 固定来源 | 实际查看的能力与在本项目中的落实 | 范围 |
|---|---|---|
| [W3C 2015 推荐规范 §3.13 与附录 D](https://www.w3.org/TR/2015/REC-scxml-20150901/#AlgorithmforSCXMLInterpretation) | 读取 selectTransitions、removeConflictingTransitions、computeExitSet 和 mainEventLoop。按活动叶顺序提名候选，比较真后代关系，记录交集；执行一次整组退出后才运行迁移动作。 | 只实现 README 列出元素，未覆盖调用、数据及历史。 |
| [W3C 2015-03-10 实现报告及断言清单](https://www.w3.org/Voice/2013/scxml-irp/) | 核查 144、355 原 TXML 的状态、迁移、守卫哨兵与使用 conf 标记的方式。将抽象 pass/fail 及目标替换成真实 final、target，测试选择 null datamodel。按报告的办法执行至成功/失败终态。 | 两份适配夹具，未报告对整个测试集的兼容认证。另读 419、421、416、570，原例含 send、数据或计时器，未计入通过数。 |
| [Qt SCXML 6.8 QScxmlStateMachine](https://doc.qt.io/qt-6.8/qscxmlstatemachine.html) | 核读 fromFile/parseErrors、submitEvent、reachedStableState、activeStateNames(compress)、finished 和 connectToState。作者先装入文件，提交事件，等稳定后读叶，这是脚本输入与每个宏步前后配置的依据。 | 比照文档中的直接宿主工作流，未进行 Qt 运行时差分试验。Qt 宿主与异步事件循环不在 CLI 内。 |

### 实现报告样例

| 原测试 | 预期 | 本地工件及实际结果 |
|---|---|---|
| [test355.txml](https://www.w3.org/Voice/2013/scxml-irp/355/test355.txml) | 未给根 initial 时激活首个状态 s0，经无事件迁移到 pass。 | tests/irp/test355.scxml；completed，pass。 |
| [test144.txml](https://www.w3.org/Voice/2013/scxml-irp/144/test144.txml) | 入队 foo、bar；先到 s1，后到 pass；错序会走通配迁移到 fail。 | tests/irp/test144.scxml；completed，pass。 |

## V1 实验结果

V0 独立脚本仅过滤预先知道的退出集，三种期望见 v0.txt。V1 从 XML 建立树，求迁移域、实际计算候选退出集，再执行有序的整组动作。补上终态退出、默认进入、队列与诊断。样例 release.scxml 是有两个独立签发区域的合成编辑工作流，不包含真实客户记录。

| 检验 | 手列预期 | 观察位置 |
|---|---|---|
| go | 先退出 c_wait、p_wait；取 p_wait/t1、c_wait/t1；进入 p_stage、c_load；下一步无事件到 p_check，再等 picture.loaded 到 c_check。 | release.json 宏步 1 |
| advance | desk/t1 与 c_check/t1 共同退出 c_check。子迁移胜，画面仍在 p_check。 | release.json 宏步 2 |
| abort | 退出 c_check、caption、p_check、picture、desk；两叶选中同一父迁移，只执行一次。 | abort.txt 宏步 2 |
| finish | picture 进入 final；done.state.picture 先于 done.state.desk；进入 published 后执行关闭退出。 | release.json 宏步 3 与 shutdown |
| 初始化自环 | 预算 3 时执行三次重入，第四次仅给出候选并报告限步。 | limit.json |
| history | 装入时拒绝，在 3:5 定位该元素。 | invalid.json |

完整测试包括跨区域抢占同级平局、targetless 与有目标迁移并存、internal/external 域、深层目标、默认初始动作、前缀、队列中断保留及错误输入。离线复跑命令见 README。已知能力差距为多目标正交配置和完整 SCXML 数据模型；V1 的单目标接口会明确拒绝它们。
