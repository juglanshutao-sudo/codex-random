# 方法四重奏 · Method Quartet

同一件器物，同一张纸，为什么一份题签带有器物说明，另一份只有“纸签”？在命令行给同一个通用函数换一次参数优先序，就能从每一层的返回值找到差别。

在本目录使用 Python 3.10+。只需标准库，开发和验证使用 Linux、CPython 3.12.14。所有样例、文字与测试均为本项目编写的合成教学材料。

```sh
python3 quartet.py run examples/exhibition.json
python3 quartet.py run examples/exhibition.json --order medium object
```

| 优先比较 | primary 组排序 | 实际进入的主方法 | 最终题签 |
|---|---|---|---|
| object | vessel-caption → paper-caption | 两个。第一个用 next 取得纸签再包装 | 校样〈馆藏【器物［纸签］】〉 |
| medium | paper-caption → vessel-caption | 只有 paper-caption，它直接返回 | 校样〈馆藏【纸签】〉 |

先读输出中的候选表。以器物维度优先时，vessel-caption 的距离键为 `[0, 1]`，paper-caption 为 `[1, 0]`。第一个不同的位置决定次序。另一个候选 audio-caption 因 Paper 不继承 Audio 被排除。然后读实际轨迹。第 22 和 25 步的 after 返回值分别是 archived 和 logged，流回 typeset 的仍是器物［纸签］。[原次序实录](evidence/exhibition.txt) · [交换后实录](evidence/reversed.txt)

## 改动一次调用

- **对照正常路径。** 把输入改为 `--args Painting Audio`。只匹配通用排版、通用字段检查、口述题签和通用存档。最终返回“馆藏【口述】”。实参始终按参数声明的位置排列。
- **打开封存的展柜。** 运行 `python3 quartet.py run examples/closed-case.json`。embargo 的常量返回截断整个内层。复制样例，将 embargo 的 `{"value":"展柜封存"}` 改成 `{"next":true}` 再运行。此时向下借钥匙、开柜、登记，返回“已打开”。[可编辑输入](examples/closed-case.json) · [封存时的实录](evidence/closed.txt)
- **预测十个记录点。** 先写下器物纸签场景中每个 record 的位置，再比较手写顺序和解释器输出。before 从具体到一般，after 从一般到具体，两层 around 在各自的 next 返回后继续执行。[可编辑输入](examples/exhibition.json) · [十个记录点](examples/ten-marks.txt)

## 保存并重放

```sh
python3 quartet.py run examples/exhibition.json --record /tmp/quartet-call.json
python3 quartet.py replay /tmp/quartet-call.json
python3 quartet.py run examples/exhibition.json --args Vessel Medium --record /tmp/quartet-error.json
python3 quartet.py replay /tmp/quartet-error.json
python3 quartet.py replay evidence/exhibition-call.json --json
```

记录含覆盖后的完整声明、实参、候选、组次序和事件，从其他目录也能重放。replay 重新执行嵌入的输入，再逐项核对结果。成功核对一份已知错误记录同样退出 0。run 正常返回退出 0，执行中的分派错误退出 1，输入或回放不一致退出 2。带 `--json` 可读取结构化结果。[缺少 next 的原始调用](evidence/no-next-call.json) · [错误回放](evidence/replay-error.txt)

## 声明与语义

一份 JSON 对应一个通用函数。每个参数自有一棵带唯一根的单继承树，根以 null 标记。order 精确列出每个参数名一次。每个方法给出唯一 id、组名、按声明顺序的特化类型数组 on，以及从头执行的 body 指令。

| 指令 | 执行效果 |
|---|---|
| `{"value":"纸签"}` | 将当前值设为字符串“纸签” |
| `{"record":"已核对"}` | 写一条带方法名和深度的事件，保留当前值 |
| `{"next":true}` | 带原实参调用下一层，将其结果作为当前值。around 和 primary 可各在一个方法体中写一次 |
| `{"wrap":["〈","〉"]}` | 将前缀和后缀加于当前值两侧 |

每个方法入口的当前值为空字符串，到方法体末尾返回当前值。没有适用方法得到 no-applicable-method。存在适用方法却缺少主方法时，在进入任何 around 之前得到 no-primary-method。主方法在链底调用 next 时得到 no-next-method，保留已发生的事件。模型仅处理正常返回及上述诊断。它覆盖类特化、单值字符串、必需参数和固定的标准方法组合。EQL 特化、多继承、更换实参、同一方法反复委托、条件系统与多值返回超出本模型。声明阶段拒绝同组重复签名，便于发现误植。真实 Lisp 的 defmethod 支持重新定义同签名方法。

```sh
python3 -B tests/v0_probe.py
python3 -B -m unittest discover -s tests -v
```

[立项目标与验收](BRIEF.md) · [逐轮记录及证据](ROUNDS.md) · [参照、来源与许可](REFERENCES.md) · [独立审查入口](reviews/README.md)
