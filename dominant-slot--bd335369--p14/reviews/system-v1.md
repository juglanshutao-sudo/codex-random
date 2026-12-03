# P14 · V1 独立系统评审

2026-12-03，评审人 `/root/system_audit`，未参与本作研发。来源为批次 `20261202-bd335369`，冻结提交 `ce00677463e52d3c1cd151089ddd8ec93186ecd5`。在仓库根目录通过下列命令建立隔离目录，以下实测均在其中使用 Linux 和 CPython 3.12.14。

```sh
review_dir=$(mktemp -d)
git archive ce00677463e52d3c1cd151089ddd8ec93186ecd5:dominant-slot--bd335369--p14 | tar -x -C "$review_dir"
cd "$review_dir"
```

## 结论

位仲裁、同 ID 的 RTR 冲突、填充和等待者重试通过。V1 的运行入口能重算原场景，单独收到导出日志的人却无法用程序重播或校验。输入的一帧出现两个 `id` 时，程序会静默采用后一个值并改判胜者。

## 实际检查

- `python3 -B probe.py` 和 `python3 -B -m unittest -v` 通过原有八项测试。重新运行 `python3 dominant_slot.py examples/classroom.json` 和 tie 样例，分别与 evidence 中的文本逐字比较，完全一致。课堂样例的 JSON 与归档在结构、值和顺序上相同。
- 依据 CiA 关于经典 CAN 的 SOF、11 位标识符、RTR 和五连位填充的说明，另做 500 次 3–9 站完整 11 位域随机仲裁（种子 3514）。先在逻辑串中找字典序最小者，只对胜者串补位，再以每个落选者与胜者的首个逻辑分歧定位其物理拍。500 个总线位串、2,438 次退出均与 `arbitrate()` 一致。[CAN in Automation，CAN CC](https://www.can-cia.org/can-knowledge/can-cc)
- 新场景使用 `tail_ticks=0`。A 的数据 ID 0、B 的远程 ID 0、同站 B 随后的数据 ID 1 都在拍 4 到达；C 的数据 ID 0 在拍 19 到达，D 的数据 ID 1 在拍 34 到达。运行 `python3 dominant_slot.py custom.json --format json`。四轮从 4、19、34、49 开始。B 队首三次尝试，前两次依次在拍 18 和 33 的 RTR 退出。第 49 拍 B 的第二帧终于进入，与 D 并列；两帧均留在 pending。队列、同拍边界和物理时间相互吻合。

## 导出日志重开

```sh
python3 dominant_slot.py examples/classroom.json --format json > own-log.json
python3 dominant_slot.py own-log.json
python3 dominant_slot.py evidence/replay.json
```

后两条均退出 2，提示 `scenario requires exactly tail_ticks and frames`。日志内保存的帧字段是 `identifier`，场景入口要求 `id`；顶层也使用另一套格式。原 README 中的 diff 需要重新提供原始场景，无法从单份日志核对别人交来的课堂轨迹。复验应只给接收者一份日志，包括原有 schema 1 存档，由程序重新执行输入并核对每拍；单改一次总线值或重试时刻后应失败，并能识别并列终态。

## 重复标识符改变胜者

```sh
cat > duplicate.json <<'JSON'
{"tail_ticks":0,"frames":[{"name":"q","station":"A","arrival":0,"id":1,"id":3,"kind":"data"},{"name":"p","station":"B","arrival":0,"id":2,"kind":"data"}]}
JSON
python3 dominant_slot.py duplicate.json
```

运行成功，并给出获权次序 p、q。删除重复字段中的 3 时，q 的 ID 1 小于 p 的 ID 2，首轮应由 q 获权。`json.loads` 在进入结构检查前已丢弃前一个键。复验时，重复的帧字段或顶层字段应在形成任何仲裁表之前被明确报告。正常场景应继续得到上述四轮边界。
