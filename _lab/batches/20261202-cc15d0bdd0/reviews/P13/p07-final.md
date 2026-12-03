# P13 V3 独立终验

**通过。** 审查人 /root/p07，2026-12-03。冻结提交 `75b54995e6977f0b53c66aaddf7a9086309f1405`，项目树 `2f979f550ee7380839da81f42609b08c1cf7481b`。逐对象校验 SHA-1 后解包至独立目录 /tmp/p07-final/P13v3，使用 Linux、Python 3.12.14，禁写 bytecode。

**原反例已关闭。** 我保留了 [V1 评审](p07-V1.md)使用的原始模型与原始输入，模型 SHA-256 为 `1bb007f962311147263a1aa1aafeacc651ec06c5e375ba3188955da70809f0d0`。运行 `python -B run.py run /tmp/p07-final/history.scxml /tmp/p07-final/events.json`，check 后为 P/B/proof。resume 事件选 P→H，转移域为 P，动作顺序为 remember H proof、exit proof、exit B、restore H proof、enter B、enter proof，最终活动叶为 proof。V1 曾在同一位置执行 fallback 并进入 draft。另在 proof 上增加 reset→draft，运行 check/resume/reset/resume。深、浅两种历史都在末次恢复前用 draft 覆盖旧值 proof；默认日志均未触发。

**最短见证经独立核算。** 从冻结目录运行 `python -B run.py compare examples/revision-shallow.scxml examples/revision-deep.scxml --alphabet examples/alphabet.json --json`，搜索访问 7 对配置后给出 resume、proofread、pause、resume。另写仅针对这个校对台模型的三叶状态模拟，以离开 desk 时记录的叶作为深历史，浅历史返回 draft，冷启动也返回 draft。按三个事件的笛卡尔积穷举长度 0–4 共 121 条输入，逐步检查两份原生模型的 242 次执行，全部叶序列与独立模拟相符。前 40 条（长度 0–3）均相同，长度 4 的 81 条中恰有上述一条分歧。末步分别为 desk/editing/draft 与 desk/editing/proof。比较深模型与自己封闭于 8 对可达配置；同一对浅深模型按 actions 观察封闭于 9 对，因为两份模型均无日志。预算 `--limit 1` 返回 2 并标为 inconclusive。

**记录重放边界。** 读取 compare JSON 中的事件数组，分别用 `run.py run MODEL EVENTS --json` 新建两份轨迹，再运行 `run.py replay MODEL TRACE`。两边各确认 5 行，末行逐字段等于 compare 的对应行。交换模型后两次均返回 2，指出模型字节不符；在各自轨迹中将第 3 行 H 记忆改为 liquid，均返回 2 并准确定位 pause、memory；删末行则报告行数不符。比较范围以所选字母表、可观察量和确定性子集为限，记录的摘要只用于模型字节校验。

`python -B -m unittest discover -s tests -q` 通过全部 15 项。此次独立复核覆盖 V1 阻断项、V3 搜索和原生回放，未运行完整 W3C 符合性套件。
