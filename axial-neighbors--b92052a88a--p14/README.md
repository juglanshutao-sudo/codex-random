# 隔枝相认 · Axial Neighbors

给上下文敏感 L 系统作者的本地命令行调试器。把光标放在某一代的某个字符上，查看它读到了哪些旧字符、跳过了哪一整枝、哪条规则胜出，以及它在新串中占据的区间。使用 Python 3.10+ 标准库，实测版本为 3.12.14。在本目录运行第一个例子：

```bash
python3 -B axial.py inspect examples/crossing.json --at 4
```

```text
G0 → G1
A[B]C
    ^ C@4
flat       B@2  <  C@4  >  —
axial      A@0  <  C@4  >  —
left    skip branch [1,4) '[B]' → neighbor [0,1) 'A'
right   word edge [5,5) ''
  failed    read-new-X       X < C > ANY (left)
  winner    read-old-A       A < C > ANY
  shadowed  fallback-C       ANY < C > ANY
emit    'Y' at new [4,5) via read-old-A
next    'X[B]Y'
```

A 自己在本步变为 X。同一步的 C 越过整个 `[B]`，仍读到旧 A，因而变为 Y。将闭括号向右挪一位，C 会进入 B 所在的侧枝。这次 C 的左邻是 B，兜底规则把它改为 Z。以下两个命令还可以对照 B 在原串和 C 在改串中的位置。

```bash
python3 -B axial.py inspect examples/crossing.json --at 2
python3 -B axial.py inspect examples/crossing.json --axiom 'A[BC]' --at 3
```

## 从整代到单个位置

```bash
python3 -B axial.py run examples/nested.json --ledger
python3 -B axial.py run examples/signal.json --steps 3 --save my-run.json
python3 -B axial.py replay my-run.json
python3 -B axial.py inspect examples/signal.json --generation 1 --at 2 --json
python3 -B verify.py
```

`run` 默认从第 0 代推进一步。账本每行给出旧位置、两套邻居、命中的规则、后继在新代的位置和内容。生长占用多字符区间，删除对应空区间，括号逐字复制。所有下标从 0 起，包含转向符和结构括号；区间为左闭右开。`flat` 按线性顺序跳过括号和忽略项，作为对照。`axial` 沿主轴前进、向上追溯附着点，在当前侧枝末端停止。`inspect` 输入旧代编号与该代的字符下标，输出这一代到下一代的解释。

回放文件保存本次实际使用的完整文法、公理、步数和每代原串。可搬到另一台机器，重算后逐代比较。检测到首个不同的代时，报告偏移、两边摘录、预期来源和重复字符的等价对齐范围。文件采用普通 JSON，供有意编辑和复算；回放检查的是自洽性。`--save` 会原子替换指定的回放文件。

## 检查规则是否总被遮蔽

```bash
python3 -B axial.py lint examples/priority.json --steps 1
python3 -B axial.py lint examples/priority-reversed.json --steps 1
python3 -B axial.py inspect examples/priority-reversed.json --axiom C --at 0
```

第一份文法中，`any` 接受每个 C，因此排在后面的 `specific` 没有任何位置能胜出。第二份交换顺序，`specific` 在 AC 的偏移 1 胜出，`any` 在单字符 C 的偏移 0 胜出。虽然 `any` 在样例公理的一步运行中出现 0 次，独立构造的 C 证明这条规则可以使用。`lint` 输出全局结论、覆盖规则或获胜见证，任选 `--steps` 才统计本次运行的命中次数。普通运行与检查也会将全局遮蔽提示写到标准错误。

## 从不一致的回放定位到旧模块

```bash
python3 -B axial.py replay examples/damaged-replay.json
```

这份故意改坏的回放返回 2。第一代偏移 2 应为 K，记录为 Z，预期区间 [2,3) 出自旧 C@2 的 `any`。纯插入会显示接缝两侧的来源及接缝上的空后继；连续重复字符会列出可产生相同结果的单次插删起点范围。工具每边展示最多 32 个原字符，列出最多六个来源行并报告余数。多个独立差异可能被包在同一差异区间内。历史编辑操作不能从这份记录中恢复。复查[插入、删除、重复字符实跑](evidence/v2-review-counterexamples.txt)。

## 回溯多代的信号来源

```bash
python3 -B axial.py lineage evidence/signal-replay.json --generation 3 --at 3
python3 -B axial.py lineage evidence/nested-replay.json --at 6 --depth 1 --json
```

第一条命令从 G3 的 X@3 出发。它由 G2 的 A@3 产生，并读取了 G2 的 X@2。沿三代的左邻关系最终找到公理 X@0。第二条命令展示一次双侧匹配：K@6 的产生者是旧 B@3，同时读取了 A@0 与 D@7。行中的区间属于当代输出，父位置属于上一代。只有通过全份回放校验的数据可进入回溯。`--depth` 默认 3，`--limit` 默认 32 个唯一位置；同代同下标合并一次。超过上限时显示未展开的位置数量。输出涵盖产生者和获胜规则正向匹配到的邻居；若要核对落选规则，使用 `inspect` 查看对应旧代和下标。[三代实跑](evidence/v3-signal-lineage.txt)

## 输入自己的文法

保存以下内容为 `my-grammar.json`，运行 `python3 -B axial.py run my-grammar.json --ledger`：

```json
{
  "axiom": "S[+A]A",
  "ignore": "+-",
  "rules": [
    {"id": "receive", "left": "S", "from": "A", "to": "X"},
    {"id": "fork", "from": "S", "right": "A", "to": "S[Q]"}
  ]
}
```

- 模块为一个可打印非空白 ASCII 字符。方括号用于结构。公理和每条后继分别要求括号配对。空公理、空侧枝和空后继都有效。
- `id` 唯一，限 1–64 个 ASCII 字母、数字、下划线或连字符。`from` 与 `to` 必填。可选的 `left` 和 `right` 各要求一个邻居；省略表示该侧无约束，字面 `*` 只匹配星号。
- `ignore` 省略时为 `"+-"`；空串关闭忽略。忽略项对邻居查找透明，自身仍可作为 `from` 被改写。把被忽略的字符列为邻居条件会收到输入错误。
- 优先级为文件顺序。首个全部条件满足的规则胜出，后续同样满足的候选标为 `shadowed`。缺省行为是保留原模块。先从旧代查询，再一次性拼接后继。
- 单代最多 4096 字符，每份文法最多 128 条规则，每次 0–32 步。最大可检查的旧代号为 31。超限会返回状态码 2，不覆盖已有回放。文件最大 4 MiB，JSON 重复键会被拒绝。
- 建立括号配对和四张方向索引的时间与字符数成正比。每个中心只尝试属于它的规则。详细路径在查询一个模块时按需生成。

## 可复查的结论

在预先定义的有限域中，逐位置比较显式树遍历与括号索引，再独立比较整代重写。12,212 个平衡词产生 58,950 对邻居结果。线性对照与树遍历有 11,172 对差异，轴向索引与树遍历有 0 对差异。另一项已发表的输入例给出相邻侧枝 `A[B][C]`，C 通过附着点找到 A。文法仅覆盖单模块、确定性、旧代上下文；支持范围和三项参照见[来源与样本](docs/sources.md)。

[可证伪协议](experiments/protocol.md) · [阶段与实测记录](docs/stages.md) · [逐词原始数据，CSV.GZ](evidence/short-words.csv.gz) · [嵌套枝账本](evidence/nested.txt) · [改一个括号的对照](evidence/edited.txt)

[独立初审、修正记录与冻结版本复验](REVIEW.md)
