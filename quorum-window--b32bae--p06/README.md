# 会前合时 · Quorum Window

跨单位会议召集人手里有几份忙时发布件，各方看不到彼此的事件详情。把每位必到者的文件和有效期列入一份清单，即可同时看到严格、宽松两种策略的可约起点。会议起点和时长都能沿报告追溯到对应的覆盖声明与忙时期间。

## 收到更新后的日历

若提议已发给参会人，收到一份更新时可以比较两次已保存的排期，判断是否要改约。演示中 A 的原件来自 Busy Veil，B 后来提交了新的暂定时段及一次硬忙。原提议是 11 月 2 日 16:30 UTC 开始的一小时会议。

```sh
python3 -B quorum.py plan examples/update-before.json --save before.json
python3 -B quorum.py plan examples/update-after.json --save after.json
python3 -B quorum.py compare before.json after.json 2026-11-02T16:30:00Z
python3 -B quorum.py compare before.json after.json 2026-11-02T16:30:00Z --policy lenient
```

严格策略下，原提议由可约变为不可约。B 的前 900 秒由覆盖内空闲变为暂定，最早改约时间为 **16:45 UTC**，正好可在 17:45 硬忙开始时结束。宽松策略保留原起点。若召集人只能 16:45:01 开始，会议就会与硬忙重合 1 秒，该次报告的时限内已无后续可约起点。[严格策略实录](evidence/update-strict.json) · [宽松策略实录](evidence/update-lenient.json)

`compare` 会复算两份报告，逐段显示候选会议内谁的状态变了、各方引用哪份证据，并列出各人前后文件的 SHA-256 与覆盖声明。报告内的编号按各自的清单解释，文件排序的变化单独不会造成来源变更。替代起点从原提议向后搜索到当前会期结束。两次排期必须使用相同会长、相同必到者代号集合，且会议全长落在两份报告的会期内。两份报告中同一代号代表同一人是召集人建立清单时的约定。比较结果中的旧、新顺序由调用者给出。

## 接收 Busy Veil 脱敏发布件

Busy Veil 导出的样本没有 METHOD 和 ORGANIZER。保留收到的原件字节，先向发送者确认发布覆盖和完整性，用本地清单为它建立身份与来源依据。示例中 `subject` 是召集人为演示建立的主体关联，`reference` 是保存于本地的交接记录代号。二者都由召集人提供，原件本身不含这些声明。[清单](examples/busy-veil.json) · [原始 ICS](examples/busy-veil.ics)

```sh
python3 -B quorum.py plan examples/busy-veil.json
python3 -B quorum.py show evidence/busy-veil-report.json
```

绑定对象内的 `profile` 为 `busy-veil`，`person` 与必到者代号一致，`subject` 是稳定的 mailto 地址或本地 URN，`reference` 命名交接依据，`sha256` 指向收到的精确字节。仍须单独声明 `complete: true`。工具检查发布器 PRODID、单组件、原生起止时刻与支持的属性；未知来源、带请求/应答角色的文件、来源散列不符、同一文件指定两人均会报错。在同一清单中，一个来源凭据须始终指向同一主体。报告标记 `LOCAL-PUBLISH` 并保存代号、凭据号和原件散列。身份绑定只能说明召集人采用了哪份交接依据，发送者身份需由召集人另行核实。

对带 METHOD 的日历仍按 ORGANIZER 或 ATTENDEE 归属。mailto 的方案名和域名统一成小写，本地邮箱部分保留大小写。双代号遇到同一主体会报错，同代号可以合并等价地址的片段。其它主体地址只统一 URI 方案名，工具不处理邮件别名解析。[RFC 3986 §6.2.2.1](https://www.rfc-editor.org/rfc/rfc3986.html#section-6.2.2.1) · [RFC 5321 §2.4](https://www.rfc-editor.org/rfc/rfc5321.html#section-2.4)

归档文件取自同仓库 Busy Veil 的 282 字节合成示例，原作负责人为 20261201-62de97/P07。所用 blob 为 `6c26c1ab83f78ded80b68623a4ab1d5d71ae9b53`，SHA-256 为 `5ae37863bd103df551b107650fc68d28a4c4f3ff3af30e689fb79985c0147255`。本项目沿用同仓库原件，未为上游文件另行授予许可，运行可完全离线。[固定版本的原件](https://github.com/juglanshutao-sudo/codex-random/blob/ba83e221ecc55c263254053181c03163147c4b0f/busy-veil--62de97--p07/examples/shared.ics)

## 跑一次二十分钟的排期

需要 Python 3.11+，使用标准库，本项目在 Python 3.12.14 上验证。以下命令从本项目目录运行。保存新报告时请选择不存在的文件名。

```sh
python3 -B quorum.py plan examples/fragments.json --save decision.json
python3 -B quorum.py show decision.json
python3 -B quorum.py explain decision.json 2026-12-03T09:30:00Z --policy lenient
```

四份 ICS 属于两位必到者。B 的覆盖从 09:10 开始，到 10:55 结束。A 有两个重叠发布片段和一份成功空回复，空回复的覆盖来自清单约定 R17。以 20 分钟为会长，严格策略给出 **10:15:15 至 10:35:00** 的可约起点。放宽暂定后，增加 **09:40:00 至 09:50:20**。起点范围两端均可取。提议 09:30 时，A、B 的硬忙共阻前 7 分钟，其中 A 的显式空闲与硬忙重叠也保留在证据中。[演示输出](evidence/fragments.txt) · [逐人逐段解释](evidence/co-blockers.json) · [可重开的报告](evidence/fragments-report.json)

## 换成自己的输入

1. 复制示例清单，使用 UTC 的 `start`、`end` 和正整数 `minutes`。为每位必到者取一个代号，`people` 将代号映射到文件数组，`file` 相对于清单所在目录。空数组表示尚未收到片段，该人全会期覆盖未知。[清单示例](examples/fragments.json)
2. 与数据提供者确认文件列出了所述期间的所有忙时，再填 `"complete": true`。发布者用 ORGANIZER 标识，应答者用 ATTENDEE 标识。同一个代号各片段须保持相同的主体地址。发出请求、失败或截断的回复会报错。取得完整成功的快照后可以原命令重跑。
3. 覆盖通常取组件的 DTSTART 和 DTEND。单组件文件缺边界时，用 `external_coverage` 给出起止 UTC 与 `reference`，并以代号在本地保管原始约定。若文件保留了一端边界，补充的边界必须与其吻合。未经确认的文件留在清单外，并为尚无文件的人保留空数组。
4. 运行 `plan`。每个策略列出所有连续空档、起点范围、过短空档和逐段阻挡者。选定起点后运行 `explain`；JSON 的 `available` 给出该策略的判定，`segments` 给出每段每个人的状态、证据编号与阻挡者。查看宽松判定时仍能看到参与者的 tentative 状态。
5. 保存后的 JSON 记录 UTC、会长、每份 ICS 的 SHA-256、覆盖来源、原始期间及结果。重开可离线复算并核对时间轴和策略。定位如 `A-2.1/1` 的证据时，查代号 A 的第 2 份文件、第 1 个组件、第 1 个期间。结果省去邮件地址、UID、文件路径和日历文本。代号由召集人选择，输出仍含忙时明细，适合交给需要这些证据的人。

## 判定规则及难点

**完整性与语义。** 本地输入约定接收带 METHOD 的 PUBLISH 与 REPLY，以及下文有本地绑定的 Busy Veil 原件。成功空回复只有在覆盖与完整性已确认后才贡献空闲时间。每个人先合并其已覆盖片段，然后检查所有必到者在每个时间段的覆盖交集。对同一人，冲突优先级依次为硬忙（BUSY/BUSY-UNAVAILABLE）、暂定、显式 FREE、完整覆盖内未列为忙。覆盖外为 unknown 并阻挡两种策略。报告分别标作 busy、tentative、free、covered、unknown。相互矛盾的片段保留全部来源。

**连续端点与共同阻挡。** Python 标准库足以展开折行、处理 UTC 及 RFC 期间，再以整数秒扫描有变化的端点。每个区间左闭右开，同一端点的结束与开始先全部更新才计算下一段。宽松策略允许暂定段加入连续空档；硬忙及覆盖未知始终阻挡。若空档长度刚好等于会长，起点范围退化成单一可约时刻。多个阻挡者共阻的一分钟只从总量扣一次。计算成本取决于端点、参与人数和导出的证据量，不依赖查询时长的分钟数。选择命令行和 JSON 方便离线环境下归档、脚本调用与复算。

## 已复核参照与适用范围

| 参照 | 阅读与对照 | 本工具采取的做法 |
|---|---|---|
| RFC 5545（2009），§3.6.4、§3.8.2.6；RFC 5546（2009），§3.3、§4.3.3 | 阅读组件、期间、多值、发布与应答约束及公开实例 | 必查方法和覆盖；解析折行、多期间、起止与正时长；公开回复样例得到两个阻挡段，共 90 分钟。[组件和示例](https://www.rfc-editor.org/rfc/rfc5545.html#section-3.6.4) · [期间属性](https://www.rfc-editor.org/rfc/rfc5545.html#section-3.8.2.6) · [iTIP 应答实例](https://www.rfc-editor.org/rfc/rfc5546.html#section-4.3.3) |
| Google Calendar API v3，Freebusy.query | 阅读每份日历的 errors、busy[] 与起止边界定义 | 使用左闭右开，失败或缺结果显式处理。[接口文档](https://developers.google.com/workspace/calendar/api/v3/reference/freebusy/query) |
| Microsoft Graph v1.0，getSchedule | 阅读 schedules 资源与 availabilityViewInterval；汇总槽默认 30 分钟，可设为 5 至 1440 分钟 | 保存每人来源和秒级端点，直接求连续解。[接口文档](https://learn.microsoft.com/en-us/graph/api/calendar-getschedule?view=graph-rest-1.0) |

Google、Graph 的对照范围是公开接口文档。实际验证对象为本地日历文件。工具接收 UTF-8、秒精度 UTC、四类 FBTYPE 与 VFREEBUSY，多组件发布需同一主体。显式 FREE 以及补外部覆盖是本地输入约定对不同导出格式的兼容。TZID、浮动时间、闰秒、事件展开、未识别的忙时类型、超出声明覆盖的期间和不完整快照会被拒绝。召集人负责校验来源身份、快照时效及完整性声明；重开时的复算用于发现内部不一致。工具不执行预约或向参与者发送消息。

## 阶段与验收

| 阶段 | 目标与实际变化 | 运行结果 | 当时剩余问题 |
|---|---|---|---|
| V0 | 以两个来源在 09:40 精确相接的金样检验策略与起点，先实现独立端点扫描 | 40 分钟会议，严格最早 10:05，宽松最早 09:40，阻挡总量分别 3000 秒和 1500 秒。[原始输出](evidence/v0.jsonl) | 当时尚未接入 ICS、覆盖声明与报告 |
| V1 | 接入本地 ICS、应答验证、多片段覆盖、冲突证据、保存、重开与候选解释；在两人金样、四片段示例、RFC 样例运行 | 9 个测试方法通过；固定种子 7101 的 180 组多片段输入，各以两种策略与独立逐秒可行起点枚举比对。回归还包括等长、秒级端点、零交集、缺覆盖、失败应答、损坏报告和错误恢复。[测试记录](evidence/tests.txt) | 依赖上游明示完整性，尚无实际供应商导出兼容性结论 |
| V2 | 据独立初审接入 Busy Veil 原件并绑定出处；归一 mailto 的方案与域名大小写 | 同一原件由“缺少 METHOD”变为可审计的本地发布，阻挡 150 分钟，两种策略起点 16:30–17:00。等价大小写的双代号被拒，同代号可合并，邮箱本地部分的大小写差异保留。12 项测试通过。[改前](evidence/v2-before.txt) · [改后](evidence/v2-after.txt) · [测试](evidence/v2-tests.txt) | 原提议遇到更新时仍须手工比对两份报告 |
| V3 | 新增 compare，在原始交接样本和两份 B 的版本上复核候选，列出来源变化并求最早可用替代 | 从命令不可用到一次得出严格改约 16:45、宽松维持 16:30。在边界之后 1 秒无后续解。全套 16 项测试通过，含来源丢失转未知、清单重排、两侧会长/人员不匹配。[改前](evidence/v3-before.txt) · [改后](evidence/update-strict.json) · [测试](evidence/v3-tests.txt) | 两份报告的个人代号须沿用同一映射；本阶段独立复验结论见文末 |

```sh
python3 -B probe_v0.py
python3 -B -m unittest -v
python3 -B quorum.py plan examples/meeting.json
python3 -B quorum.py plan examples/rfc-reply.json
python3 -B quorum.py show evidence/fragments-report.json
```

金样的严格可约起点为 10:05–10:20，宽松为 09:40–10:20。RFC 样例于 1997-07-01 的 09:00–10:00 和 14:00–14:30 阻挡，08:00–09:00 恰好容纳一小时会议。[金样结果](evidence/meeting.txt) · [RFC 样例结果](evidence/rfc-reply.txt)

**作者与材料。** 本批 P06 项目由 Codex 实现。RFC 样例仅沿用 RFC 5546 §4.3.3 的公开日期、期间数值与主体角色，文件头、标识、地址及折行由本项目编写。RFC 文档版权与许可见 [IETF Trust Legal Provisions](https://trustee.ietf.org/documents/trust-legal-provisions/)。除下文归档的 Busy Veil 原件外，其余日历、测试和报告为本项目生成的场景数据，未使用真实个人日历。项目运行无需下载外部数据或第三方软件包。

## 独立验收

真实 Busy Veil 发布件按来源绑定后可直接排期。前后报告在严格策略下把 16:30 的提议推迟到 16:45，新增的一秒硬忙足以排除最后一个候选。 [复验记录与受审版本](../_lab/batches/20261202-b32bae84e856/reviews/P06/README.md)
