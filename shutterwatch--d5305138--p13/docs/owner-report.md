# P13 负责人交接报告 — V3 / 1.1.0 / 规则 2

**作者 `/root/p13`，项目 `20261202-d5305138-P13`，目录 `shutterwatch--d5305138--p13`。** 完整八关保留；守卫调查/外围分工已经改变实际行动，已做本轮真实验证，交原评审复验。状态仍为 `implemented_pending_review`，没有作者自行签署的独立通过。本轮没有 Git、子代理或其他项目修改。

本报告对应 **1.1.0 / 规则 2**。恢复版本 1.0.1 的旧报告另存 [历史报告](history/owner-report-v1.0.1.md)，旧证据仍在 `evidence/` 根目录；当前证据全部位于 [evidence/v3](../evidence/v3/README.md)。恢复本身没有被计算为 V3。

## 1. 实质变化及玩家策略

旧规则中接报守卫也走向同一个旧坐标。新规则使直接证据的报告者调查落点，接报者去另一条外围路线，抵达后朝外观察。外围岗位依据静态地图中的通路分支、距离和直通窄口选择；同伴槽位来自当班编号表，不使用隐藏玩家位置、实时同伴位置或全局警报控制者。

原始线索年龄小于 8 拍时，外围岗位距证据 2–3 步；达到 8 拍后改为 4–5 步。声音证据 18 拍失效、目击 24 拍失效。收到超过 12 拍的报告不激活任务；重复接报不刷新原时间与期限；接报者不转发旧线索。新本地目击或声音可以替代借来的任务。直接调查到达落点后有限搜索，再回巡逻。

实际第四关的普通命令遭遇给出了不同决策结果：

| 拍数 | 当前真实行为 |
|---:|---|
| 157 | 玩家扔硬币到 `(18,6)`；A 听见，报告经材质声场传到 B，延迟至 t159 |
| 159 | B 接报后选择门口 `(20,6)`，A 保持调查者 |
| 160–164 | B 开门、走到门口；t163/164 朝外驻守，A 在落点搜索 |
| 165 | 原线索已有 8 拍；B 改去 `(15,8)`，实际移动而非只改标签 |
| 174–177，停留分支 | B 途中亲眼重新看见玩家，新目击替代旧声音；t177 找到玩家，被捕 |
| 172–215，撤离分支 | 玩家在 B 到来前穿过南侧通道，旧线索到期，t215 回入口撤退 |

共同前缀与两个结局均由正常命令产生，未注入状态。撤离分支是**成功脱离后放弃任务**，不冒称第四关胜利；回执没有结算，硬币消耗保留。完整八关胜利路线另外验证。完整玩法分析与再现命令见 [协作遭遇](cooperation.md)，实际状态来自先核验真实 CLI 回放再提取的 [时间线](../evidence/v3/cooperation-timeline.json)。这个诊断文件包含作者全知状态，正常 UI 不显示它。

第四关 B 的巡逻调整至东门附近，使普通玩家有机会听见本地交接。没有减少守卫、目标或机关，也没有强制报警；静默路线仍能避免协作。原作者路线在新巡逻下确实失效，随后仅用普通命令改走东侧墙外的绕行，保持全部主支档案。

## 2. 信息边界与工程实现

`decide(guard, observation, navigation, tick)` 仍没有 Session 或全局玩家参数。每拍先采样所有守卫的本地视听，再按固定编号处理动作；避免第一名守卫先开门造成后处理者在同一采样阶段看见不同世界。报告传播以发送时的声场与同伴位置判断，实际送达两拍后。导航闭包捕获地形、门与同伴占位，不捕获玩家坐标。

`coordination.py` 只接受不可变地形、证据锚点、报告者自身位置和范围。它选出静态通路岗位，普通门仍需实际打开，锁门与同伴阻挡可能让岗位到不了；到期仍放弃，不瞬移。测试发现“度数为二的墙角”可能错误抢在窄口前，已用真正两端相通的窄口优先规则修正，红绿过程保留。

玩家可见守卫才显示新状态。通报或回应必须通过声场抵达玩家，才进入 `heard_reports`；`intel` 从这些历史声明计算年龄、剩余时间和绝对失效拍，不查询隐藏守卫当前任务。对隐藏玩家位置作八组反事实替换时，包含整个协作过程的守卫/报告轨迹完全相同。调换守卫数组次序也保持同样结果。

当前存档、回放的逐动作完整状态包括角色、case、岗位、年龄阶段、报告队列、接收槽位及玩家听闻。加载仍从初始配置重执行所有动作，同时核对 digest、公开地图、公开情报和最终快照。篡改听闻岗位后重新计算外层 checksum，仍被逐动作公开状态检查拒绝。

## 3. 已修复问题与实际失败证据

- **P13-CR-OBS-001：** 关灯或用布遮灯后，教程立即提示“灯已熄灭，向门旁移动”。两种普通命令都覆盖，真实 PTY 也按 E 关灯并看见新提示。作者标记“实现修复，待原评审复验”；未修改独立 review JSON 中的状态。
- **外围选点：** 新已知答案要求 `(7,3)` 的直通窄口优先，初次实际选到了 `(6,5)` 的墙角。修正后测试通过；没有改掉期望来迎合实现。
- **测试夹具污染：** 初次声学测试修改了共享关卡定义，引起后续教程 IndexError。修正为复制关卡后才改夹具；属于测试错误，不伪称产品故障。
- **目击方向反馈：** 在真实协作捕获案例中，目击发生时朝西，导航随后转北，旧日志误报了转身后的朝向。新增断言真实失败，再保存感知时朝向，捕获反馈现在与目击条件一致。
- **PTY 情报展示：** 初次 PTY 断言发现 `intel` 只有剩余拍数，没有明确绝对失效拍。补上 `t175` 后重跑全部终端流程通过；失败原始字节与 traceback 均保留。

这些过程见 `red-cooperation-and-hint.txt`、`cooperation-expanded-initial.txt`、`cooperation-expanded-green.txt`、`red-observation-facing.txt`、`pty-initial-failure.txt` 和 `key-cooperation-initial.ans`。`first-v1-route-on-v3.txt` 与 `pre-log-correction-verification-run.txt` 明确属于中间版本，不用来冒充最终冻结结果。

## 4. 当前实际验证

环境为 Python 3.12.16、Linux 6.18.64，原生终端。游戏只依赖标准库；PNG 证据工具使用 Pillow 和本机等宽字体。具体环境、命令和内容摘要见 [run-context.json](../evidence/v3/run-context.json)。

| 验证 | 本轮实际结果 | 当前证据 |
|---|---|---|
| 全部单元/集成测试 | **52/52** | `evidence/v3/unit-tests.txt` |
| 独立小模型 | 作者另写的无生产导入模型；手算岗位时间线 + Bellman–Ford 的 80 张小声场全部一致 | `tests/reference_model.py`、新增测试与上述日志 |
| 手写教程 | 35 动作、91 拍、won | tutorial replay / terminal / verification |
| 原被捕分支 | 19 动作、32 拍、captured | capture 三件套 |
| 原撤退分支 | 3 动作、2 拍、retreated、硬币剩 5、不解锁 | retreat 三件套 |
| 当前完整战役 | **721 动作、8/8 关、1772 总拍、16 档案、支持 8、额度 28** | campaign 三件套 |
| 协作被捕 | 59 动作、177 拍、被 B 找到、消耗 1 硬币 | cooperation-capture 三件套 |
| 协作脱离/撤退 | 70 动作、215 拍、retreated、消耗 1 硬币 | cooperation-escape 三件套 |
| 真实超时 | 第五关 7 动作、第 180 拍 failed | deadline 三件套 |
| 战役保存重进 | 第 **360** 动作后换进程；全 actions 与最终 digest 一致 | midpoint/resume 终端输出与 summary |
| 协作保存重进 | t157 报告在途、第 39 动作；t159 分工已生效、第 41 动作；两次换进程后同账本/同 digest | case-157/159 save/resume 输出与 summary |
| 真实 PTY | 80×40；WASD、箭头、步态、E 关灯、保存、帮助、Q、重开、intel、回放左右键；4 组流程全 exit 0 | `keyboard-check.json`、4 份 `.ans` |
| 视觉检查 | 首屏、灯灭提示、守门、旧线索改岗 4 张实际文本渲染已打开检查 | 4 张 `.png` 与对应 `.txt` |
| 旧版本兼容 | rules 1 的旧 723 动作回放经新入口自动选择冻结引擎，得到原 digest | `legacy-dispatch-verification.txt` |

逐关胜利拍数 **65、180、154、210、230、228、419、286**；全部主线、上述支线和最高支持结局完成。完整路线仍剩 coin6 / cloth3 / smoke2 / wedge2，没有一次性装备消耗或购买。第四关路线虽然改变，恰好仍为 230 拍；整个动作数从旧 723 变为当前 721。

当前完整战役 digest：

```text
aacfaf02e53e1e939d37ed72f50d0b435d32e2f7aad65a68063124eaf6b1789f
```

当前关卡内容 SHA-256：

```text
60b63f233c04f4717d0566217969793dfc61498054dc111d725a0f3a9a36121e
```

实际命令可直接重跑：

```bash
python3 -m unittest discover -v
python3 tools/verify_playthroughs.py
python3 tools/check_pty.py
python3 -m shutterwatch replay evidence/v3/campaign-replay.json
python3 -m shutterwatch replay evidence/campaign-replay.json
python3 tools/trace_cooperation.py
```

完整 CLI argv 随各 `*-terminal.txt` 保存。两个 `.ans` 协作/回放文件及两份教程文件是真正 POSIX PTY 接收字节；PNG 是这些文字的渲染，**未声称浏览器或桌面截图验证**。

## 5. 版本兼容与冻结边界

在改动前将原 1.0.1 的 9 个 Python 文件逐字节复制到 `shutterwatch/legacy_v1/`；清单和哈希为 `legacy-source-manifest.json`，测试再次核对每个冻结文件。旧地图、作者路线、失败例和原始回放保留。运行 `python3 -m shutterwatch.legacy_v1 --save 原路径` 可继续规则 1 存档。

规则 2 默认用 `campaign-r2.json` / `practice-N-r2.json`，旧版仍用原文件名。当前 gameplay load 拒绝旧规则文件并给出继续命令，当前会话与旧文件字节保持不变；不是静默迁移。回放入口先验证外层封装，再选择规则对应的冻结引擎；无法匹配的关卡/规则明确报错。

当前生产范围清单由 `python3 tools/freeze_manifest.py` 生成，位于 `evidence/v3/production-v1.1.0.json`。它包含源码、冻结旧引擎、测试、工具、普通命令示例和稳定设计文档；排除 project.json、owner-report、iterations、history、reviews、所有 evidence 和自身，避免自引用。它只是声明范围的 hash；根代理另外固定 Git commit / tree / canonical source hash，作者不冒称已有新远端 SHA。

## 6. 参照、评审与局限

本轮实际重新读了 Codex Designer 主说明与方法论、自己的设计/源码/owner/iterations、三份任务 brief 和根说明书相关规则；原三项一手深入阅读记录完整保留并延伸到 V3 的具体决策，见 [references.md](references.md)。没有复制 Harmonist、Invisible, Inc.、Cogmind 的代码、关卡、文字或媒体；没有把参照阅读计作需求调研或实际游玩。

独立评审文件由原 `/root/review_creative` 负责。其历史初评曾通过并留一个 minor，原始 raw 后来丢失；恢复报告明确当前完整交付仍待复核。原评审已知道旧地图，本轮只称终审/复验，不能声称又做一次首次盲玩。作者没有编辑独立评审文件或把测试通过当作独立通过。

仍有明确局限：静默作者通关不触发协作，遭遇分支是另写的作者验证；岗位只看静态建筑，短暂占位或锁门可能让任务到期前走不到；第六关 419 拍长返程未缩减，节奏需要真实玩家判断；八张原创地图没有随机生成；两种低支持结局已实现但本轮没有各另跑整场；只实测 Linux/POSIX，没有声称 Windows 原始键盘或屏幕阅读器用户测试。作者能查看隐藏状态，所以全路线与遭遇分支均不是盲测。

交接目标：由原评审基于 README 复验 P13-CR-OBS-001、普通命令协作分支、版本入口和冻结证据。若有具体发现，仍由本作者修复；不预签独立结论。

## 7. 当前生产范围冻结

44 个声明范围文件的规范条目 SHA-256 为 `6ebcf33e3dc0df458948ca96cc1fce0b33da1a72efbd8b9be8da823cce6e6ee2`。这是 `production-v1.1.0.json` 的 production scope hash，不是根代理 canonical Git source hash。该清单已逐文件重新核对；源码此时交接冻结，当前独立终审待原评审。
