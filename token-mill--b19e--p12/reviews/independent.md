# V1 独立审查

审查者 `/root/p14`。从 `69cfdfaf4793d1a913dd86853a254f8e2dd63957` 独立解出 P12。核对 Thompson 构图、字符集合分栏、子集 BFS、接受优先级、回退扫描、见证恢复与导出。阅读 flex 的等长取首规则、re2c 的 unreachable-rules 条目及项目中关于 Cox 的方法说明。

```sh
python3 -m unittest discover -s tests -q
python3 token_mill.py inspect examples/rules.json >/tmp/b19e-p14-review12/inspect.json
cmp /tmp/b19e-p14-review12/inspect.json evidence/inspect.json
python3 token_mill.py scan examples/rules.json examples/source.txt >/tmp/b19e-p14-review12/scan.json
cmp /tmp/b19e-p14-review12/scan.json evidence/scan.json
python3 token_mill.py table examples/rules.json >/tmp/b19e-p14-review12/table.json
printf abc | python3 token_mill.py trace examples/rollback.json -
```

六项通过，两个新导出逐字节一致。自编独立枚举用 Python re.fullmatch 比较另五条表达式 `(a|ab)+`、`(b|ba)+`、`[ab]+`、`[ab][ab]`、`a(b|a)*`；按长度再按字典序枚举 ab 字母表 1 到 6 字节所有输入。报告的 8 对冲突及其最短词均与枚举相同。trace 将 abc 回退为 LETTER(a) 并报告 end=1。对标准输入的非 ASCII 字节、未匹配的 !、1 MiB+1 字节分别实际返回 2、空 stdout、encoding/unmatched/file_limit 诊断。

## 需要修复 · 独立导出的表丢失规则动作

各建一个合法规则文件，分别为 `{"rules":[{"name":"A","pattern":"a","skip":true}]}` 与 `{"rules":[{"name":"A","pattern":"a","skip":false}]}`。对两个文件运行 `python3 token_mill.py table FILE`，两份输出字节完全一致。对各文件运行 `printf a | python3 token_mill.py scan FILE -`，一份返回 []，另一份返回含 A(a) 的记录。运行表足以还原接受标签，无法独立还原宣称可重放的词元流或 show-skipped 中的 skip 属性；保存工件后无法从表找回这位信息。

**判定**：核心算法通过；导出验收需修复后复验。建议在表中携带有序的名字与跳过动作，并由仅消费导出表的读者对含跳过项、回退和无匹配位置的输入对拍。
