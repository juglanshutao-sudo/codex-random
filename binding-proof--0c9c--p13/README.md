# Binding Proof · 表达式括号见证

给语言维护者输入一张运算符表和一棵 AST，得到保持每一层分支的最少括号文本。每对括号附带删除后的表达式和新解析树，方便在语言演变时检查优先级改动。Python 3.10+，仅用标准库。

```sh
python -B binding.py examples/mixed.json
python -B binding.py examples/power.json
python -B -m unittest -v
```

文件含 `table` 和 `ast` / `source` 二者之一。原子是 ASCII 标识符或十进制数字字符串。树节点是 `[op, operand]` 或 `[op, left, right]`。前缀表的值是右侧阈值，中缀表的值是优先级与结合方向（left 或 right）。优先级范围 0–10000。左结合中缀右侧阈值为 p+1，右结合为 p。解析器在下一个中缀优先级大于或等于当前阈值时继续。表达式开始处允许任何声明的前缀。括号创建阈值 0 的独立环境。相同拼写允许兼任中缀和前缀，位置决定角色。运算符按最长优先分词，输出在相邻 token 之间留白防止合并。语法不含调用、后缀、隐式乘法和运算符链特例。

V1 通过从少到多枚举子树括号组合，返回首个能恢复原树的解，支持最多 14 个运算节点。可见 `evidence/v1-report.json`、`evidence/v1-tests.txt`、`evidence/v1-sha256.txt`。示例输出 `(a @ ~ b) + (- c + d ** e)`；两对括号各有独立反例。偏移为从 0 开始的字符位置，含两端。命令也接受 `-` 以从标准输入读 JSON。错误诊断写到 stderr，退出码 2。

## 参照与设计

- matklad 的带左右 binding power 的 Pratt 循环给出小型手写解析器的技术基准。我们采用右递归阈值，并把中缀、前缀都交给输入表定义。参照还支持后缀和下标，本工具的目标是前缀与中缀的最小括号证据。[Simple but Powerful Pratt Parsing](https://matklad.github.io/2020/04/13/simple-but-powerful-pratt-parsing.html)
- Max Bernstein 展示了按方向传递优先级的打印器，其加法、乘法允许结合律平铺。我们的比较以 AST 相等为准，即使运算符和各叶相同也保留嵌套方向。这给树的生成器和序列化测试提供了可核查的判定标准。[Precedence-aware pretty printing](https://bernsteinbear.com/blog/precedence-printing/)
- Python 官方语法对幂和一元运算规定了左右不同的绑定方式。我们把 `-a**b` 和 `a**-b` 作为交叉检查，记录标准库真实 AST 输出。Python 的调用、比较链、求值语义超出本工具的语法范围。[Python Language Reference §6.5](https://docs.python.org/3/reference/expressions.html#the-power-operator)
