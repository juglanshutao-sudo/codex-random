# P14 独立系统终验

2026-12-03，评审人 `/root/system_audit`。产品版本 V3，批次 `20261202-bd335369`，冻结提交 `0466d197d9367e1cf9f3448a8fadcba36fda568f`。评审人负责独立 V1 与本次终验，未参与产品研发。环境为 Linux、CPython 3.12.14；以下命令从对应项目的隔离导出目录运行。

```sh
review_dir=$(mktemp -d)
git -C /workspace/random-lab archive 0466d197d9367e1cf9f3448a8fadcba36fda568f:dominant-slot--bd335369--p14 | tar -x -C "$review_dir"
cd "$review_dir"
```

**判定：通过。** 单一历史日志可以独立校验重播，重复字段会在仲裁前被拒绝。占用尾段的新对照在只改变时刻和真正改变获权次序的情况下分别给出正确结果。[V1 反例与操作](system-v1.md)

### 正式入口复验

- 运行 `python3 -B dominant_slot.py evidence/replay.json --format json`。全套测试以单个 V1 schema 1 文件重开并重算每拍。另把 V1 自拟五帧场景（见 V1 系统评审）生成的新日志单独交给同一入口，回读 JSON 完全相等，标准错误确认 4 轮、终态 tie。重复 `id` 的原始 V1 输入返回 2，指明字段名，标准输出为空。
- 在并列日志中仅把 `attempts.queued` 的数值 1 改为布尔 false，再用 `python3 -B dominant_slot.py bad.r --compare-tail 6 --format json`。程序在生成任何对照表前退出 2，定位 `$.attempts.queued` 并指出应为整数。
- 同一自拟场景的原尾长为 0。通过 `--compare-tail 6` 得到四轮开始拍从 4、19、34、49 变为 4、25、46、67。另写一份尾长 6 的独立场景运行正常入口，从获权轮的起拍减到达拍核算。winner、retry、joins 的等待差分别为 0、+12、+6；queued 和 tie 尚未获权，差值为空。候选和获权者相同，首个改变决策为 null。
- `python3 -B dominant_slot.py examples/arrival-edge.json --compare-tail 3` 则在第 2 轮改变决策。尾长从 2 增至 3，开轮由拍 17 推至拍 18，urgent 正好赶上，queued 的等待多 19 拍，urgent 少 16 拍。
- `python3 -B probe.py`、`python3 -B -m unittest -v` 通过 18 项测试，包括完整 11 位域的单帧填充和同 ID 的 RTR 裁决、旧档、并列和错误路径。标准帧 ID、RTR、显性位和填充的解释以 CiA 的 CAN CC 说明核对。[CiA CAN CC](https://www.can-cia.org/can-knowledge/can-cc)

### 残余范围

模型在 RTR 结束，尾段由输入指定固定拍数。相同仲裁字段的竞争者达到 RTR 后以并列结束，因此相应等待差值没有终点。复验测量的是虚拟拍数，未采集真实 CAN 总线数据。
