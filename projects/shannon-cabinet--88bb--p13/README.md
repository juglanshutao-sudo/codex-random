# Shannon Cabinet · 布尔公式对照台

修改组合逻辑后，怎样找出一个会让新旧公式输出不同的输入？把两个公式交给 Shannon Cabinet，就能得到等价判定、左右两式和差异函数各自的精确满足赋值数，以及可直接复测的完整反例。程序用 Python 3 标准库运行，下面的命令都从本项目目录执行。

## 找出进位逻辑里漏掉的一项

```sh
python3 -B cabinet.py --case examples/carry.json
```

示例左式用 `(a & b) | ((a ^ b) & cin)` 计算进位，右式简化成了 `(a & b) | (a & cin)`。在声明的四输入空间中，两式分别在 8 和 6 种赋值上输出 1。令 `a=0, b=1, cin=1` 时，左式输出 1，右式输出 0。未接入公式的 `spare` 可取任意一位，因此共 **2 / 16** 个输入使两式不同。[终端结果](evidence/carry.txt)

![进位例子的三个根及共享子图。虚线表示选择 0，实线表示选择 1。](evidence/carry.svg)

```sh
python3 -B cabinet.py '!(x | y)' '!x & !y' --order x,y --json
python3 -B cabinet.py --case examples/carry.json --dot carry.dot
```

DOT 图保存第一次指定顺序下的三棵根，虚线取值 0、实线取值 1。图中共享的子函数只画一次。有 Graphviz 时可用 `dot -Tsvg carry.dot -o carry.svg` 排版。输入 JSON 至少包含字符串 `left`、`right`，以及可选的变量名数组 `order`。[输入实例](examples/carry.json)

## 帮两个四位字选择变量顺序

```sh
python3 -B cabinet.py --case examples/word-equality.json --alt-order a0,b0,a1,b1,a2,b2,a3,b3
python3 -B cabinet.py --case examples/word-equality.json --search 256
```

给定 `a0,a1,a2,a3,b0,b1,b2,b3` 时，四位相等函数使用 45 个决策节点。相同公式按位交错排列只需 12 个，16 种相等输入均保留。自动搜索实际试了 166 种排列，也找到了 12 个节点的顺序。它只证明本次找到了这个值。此例的搜索方法不保证全局最优。[手工比较](evidence/order-comparison.txt) · [自动搜索](evidence/order-search.txt)

`--search N` 以可从三个根到达的**不同决策节点总数**为目标。最多六个变量时枚举排列，所有排列都成功构造后才标注全局最优。七个及以上变量时，反复试着把一个变量移到另一位置，每轮接受最好的严格改进。输出列出尝试次数、超过节点预算的次数和停止原因。预算 1–5000 次含初始顺序。`--alt-order` 可重复，须使用同一变量全集。用 `--order` 传回找到的排列即可导出该图。

## 输入与结果约定

- 变量为英文字母或下划线开头的 ASCII 标识符，大小写有别。常量为 `0`、`1`。运算符按优先级从高到低为 `! ~`（非）、`&`（与）、`^`（异或）、`|`（或）、`->`（蕴涵）、`<->`（等价）。蕴涵右结合，其余二元运算符左结合。命令行公式请加引号。
- 默认顺序是两式中所有变量按名称排列。显式顺序必须包含每个出现的变量，可另列自由输入。程序按此全集计算 `universe_size`，精确计数使用任意精度整数。
- `roots` 的整数句柄在一次构造内部有效。左右根相同即等价。跨顺序比较请看计数和节点数。非等价时，`counterexample` 是按声明顺序以 0 优先取得的完整赋值，`at_counterexample` 给出对应的左右输出。
- 适用于两值组合逻辑。每式最长 65536 字符，每个变量全集至多 128 项。默认每次构造最多分配 100000 个非终端节点（包括中间式），单次 apply 最多缓存 `max(1024, 4 × node_limit)` 个非终端节点对。可用 `--node-limit` 调整到 1–1000000。规模超限或输入有误时退出码为 2，完成一次有效比较时为 0。

## 实现与复验

`expressions.py` 把中缀公式转为后缀指令。`robdd.py` 按固定层序递归合并两图，返回已存在的相同节点；低、高分支相同则略去当前层。计数沿每条边乘以中间略过变量的赋值数，再补齐第一个决策节点之前的自由变量。差异函数为左右根的异或。搜索每次在新的管理器中重建图，避免把各次构造中未再使用的节点计入结果。

```sh
python3 -B verify_core.py
python3 -B -m unittest -v verify_cli verify_orders
sha256sum -c evidence/v3.sha256
```

[三项参照与适用范围](docs/sources.md) · [V0–V3 和独立复验](docs/review.md) · [元数据](project.json)
