# 显性位仲裁台 · Dominant Slot

两站同时发出标准 ID `0x000`，第三站发出 `0x001`。谁先占用链路？用终端逐拍看每个站驱动的位、实际总线值，以及每个落选站何时再试。[四轮样例输出](evidence/classroom.txt)

```sh
python3 dominant_slot.py examples/classroom.json
python3 dominant_slot.py examples/tie.json
python3 dominant_slot.py examples/classroom.json --format json
```

在本目录运行，Python 3.10+ 标准库，实测 CPython 3.12.14。可复制课堂样例修改到达时刻、标识符或帧类型。脚本与轨迹均为本地合成教学材料。

## 从首轮读起

| 绝对拍 | 逻辑位置 | 发生了什么 |
| ---: | --- | --- |
| 5、11 | 填充，无逻辑序号 | 连续五个相同物理位之后，所有仍在发送的站共同发出反相位。 |
| 13 | 逻辑 11，ID0 | delta 发 1，sample 和 poll 发 0，总线为 0。delta 退出，后面的驱动栏显示点号。 |
| 14 | 逻辑 12，RTR | poll 的远程帧发 1，sample 的数据帧发 0。sample 获权。 |
| 16 | 保留占用时段 | late 到达，等到第 24 拍才可参加新一轮。 |
| 24 | 新 SOF | poll 和 delta 从头重试，late 首次加入。poll 在本轮获权。 |

本轨迹从 SOF 编号 0 起，ID10 至 ID0 对应 1 至 11，RTR 为 12。所有物理拍从脚本起点 0 起算。每行只计正在发送的站，0 为显性，总线值为逐位与。在 RTR 后结束采样；若此处恰形成五连位，后续字段才会占用下一拍。

## 编写到达脚本

```json
{
  "tail_ticks": 9,
  "frames": [
    {"name":"sample","station":"sensor","arrival":0,"id":"0x000","kind":"data"},
    {"name":"poll","station":"scope","arrival":0,"id":0,"kind":"remote"}
  ]
}
```

- `arrival` 是非负整数绝对拍，到达拍等于开轮拍的帧可加入。仲裁或占用中途到达的帧等到下一次开放。各站有本地 FIFO，每轮只有队首可发送。同站同拍到达时按文件顺序入队。
- `name` 为全局唯一帧名，`station` 为虚拟站名。两者可用字母、数字、下划线、点、短横线。标准标识符可填 0 至 2047 的整数或带 `0x` 前缀的至多三位十六进制字符串。
- `kind` 可取 `data`、`remote`，两者 RTR 值分别为 0、1。
- `tail_ticks` 是唯一获权后、从 RTR 下一拍起到再次开放前的额外占用拍数，允许为 0。样例用 9 拍让课堂复盘更短。帧尾、间隔等真实开销统一由此输入代理。开放时刻等于首拍加实际前缀长度再加该值。
- 两个以上发送者通过 RTR 后仍存活，报告 `tie` 并停止。此时后缀的行为超出模型，`arbitration_wins` 只含先前已确定的单独获权者。将其中一帧到达时间移到另一轮，可继续比较。模型覆盖经典 CAN 标准 11 位数据帧和远程帧的正常前缀，只使用虚拟时钟。

## 复播与检验

JSON 中的 `frames` 记录规范化输入（标识符字段为十进制 `identifier`），`rounds[].ticks` 记录每个物理拍。`losses` 给出退出的帧、字段、逻辑位置和绝对拍。`retry` 列出本轮落选者，下次可争用时刻见 `next_open`。并列时该时刻为 null。`pending` 包括尚未获权的输入帧，`attempts` 中 0 表明该帧尚未参加一轮。[完整 JSON](evidence/replay.json) · [并列样例](evidence/tie.txt)

```sh
python3 probe.py
python3 -m unittest -v
python3 dominant_slot.py examples/classroom.json | diff - evidence/classroom.txt
python3 dominant_slot.py examples/classroom.json --format json | diff - evidence/replay.json
python3 dominant_slot.py examples/tie.json | diff - evidence/tie.txt
```

V1 的八项测试包括 4,032 对不同六位输入映射到 11 位后的胜者和首个分歧位置、全部 4,096 个单帧前缀的独立填充序列，以及所有 2,048 个相同 ID 的 RTR 裁决。[原始测试输出](evidence/tests-v1.txt) · [阶段与参照](evidence/stages.md) · [评审记录](reviews/README.md)
