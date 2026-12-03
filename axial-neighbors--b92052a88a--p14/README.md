# 隔枝相认 · Axial Neighbors

给上下文敏感 L 系统作者的本地命令行调试器。把光标放在某一代的某个字符上，查看它读到了哪些旧字符、跳过了哪一整枝、哪条规则胜出，以及它在新串中占据的区间。只需 Python 标准库。在本目录运行第一个例子：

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

回放文件保存本次实际使用的完整文法、公理、步数和每代原串。可搬到另一台机器，重算后逐代比较。检测到第一处代串差异时报告代号。文件采用普通 JSON，供有意编辑和复算；回放检查的是自洽性。`--save` 会原子替换指定的回放文件。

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
