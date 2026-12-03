# 只交一次

红票和蓝票是两件不同的东西。写下它们怎样换成两份回执，即可从证明树读出每一笔交付发生在哪个分支。这个教学语言接受手写证明，也能按库存、规则和目标自动找证。Python 3.12 标准库即可运行。

```sh
python3 demo.py
python3 ledger.py check examples/counter.once -o /tmp/my-ticket-proof.json
python3 verify.py examples/counter.once /tmp/my-ticket-proof.json
python3 ledger.py solve examples/production.once -o /tmp/my-work-proof.json
```

### 写一份交付

```text
linear red : Ticket;
linear blue : Ticket;
rule stamp : Ticket -o Receipt;
goal Receipt * Receipt;
proof (pair (app stamp blue) (app stamp red));
```

保存为 `desk.once`，运行 `python3 ledger.py check desk.once`。交换最后一行中的红、蓝次序仍然成立。把两处都写成 `red`，两张回执的类型仍相同，检查却会列出红票被消费的两处行列和子树路径。

```text
*-I  [blue, red] ⊢ (Receipt * Receipt)
├─ -o-E  [blue] ⊢ Receipt
│  ├─ keep  stamp  [∅] ⊢ (Ticket -o Receipt)
│  └─ id  blue  [blue] ⊢ Ticket
└─ -o-E  [red] ⊢ Receipt
   ├─ keep  stamp  [∅] ⊢ (Ticket -o Receipt)
   └─ id  red  [red] ⊢ Ticket
```

方括号是该子证明消费的线性绑定。上例的 `stamp` 两次出现在树上，均使用持久上下文，故都标为 `∅`。

### 语法与作用域

声明可跨行，以分号结束。用 `#` 写到行尾的注释。标识符用 ASCII 字母、数字和下划线，以字母或下划线开头。证明构造名为保留字。类型的原子按拼写区分，无需预声明。单个程序有一个目标和至多一个手写证明。

| 声明 | 含义 |
|---|---|
| `linear x : A;` | 一份命名库存。包括一次性的操作许可证，例如 `Box -o Signed` |
| `keep k : A;` | 可重复引用的事实，允许不用 |
| `rule f : A -o B;` | 可重复调用的规则，每次都要给出 A 的新证据 |
| `goal A;` | 最终要证明 A，全部初始线性库存都须交代 |
| `proof e;` | 可选的显式证明项，用 `check` 校验 |

类型包括原子、单位 `1`、张量 `A * B`、线性蕴含 `A -o B` 和括号。张量左结合且优先级较高，蕴含右结合。三份同型库存用三个名字表达。左右交换由证明完成；不同括号结构可用 `split` 后再 `pair` 重组。

| 证明项 | 推导 |
|---|---|
| `x` / `unit` | 引用绑定 / 从空线性上下文得到 1 |
| `(pair a b)` | 将不相交的消费集合并，得到张量 |
| `(split p x y body)` | 拆开 p 的张量，在 body 各使用一次 x、y |
| `(drop1 u body)` | 消费一个单位证明，再交付 body |
| `(fun x A body)` | 引入局部线性参数并在 body 中用它一次，得到 A -o B；捕获的库存也计入该函数的消费 |
| `(app f x)` | 函数与参数的线性消费不相交，参数类型符合定义域 |
| `(bind e x body)` | 把中间结果命名为 x，在 body 中恰用一次 |

禁止遮蔽仍可见的名字。不同兄弟分支可各自用同一局部拼写。内核按引入节点给局部绑定加上路径，例如 `key@root`。每个叶节点记录来源，每次合并都检查交集，每次离开局部作用域都核销引入的绑定。树根须与目标同型并覆盖全部线性声明，持久事实和持久规则可以任意复用。

### 搜索结果与重验

| 输出 | 退出码 | 可以断言的事实 |
|---|---:|---|
| PROVED | 0 | 已有证明，内核已从证明项推导出目标 |
| REFUTED | 1 | 有可复验的守恒反证，目标不可达 |
| REJECTED | 2 | 程序、当前证明项、证书或调用有误，消息给出原因 |
| UNKNOWN | 3 | 本次搜证未得结论，可改变证明、策略预算或深度 |

`solve` 根据声明工作，可省略 `proof`。算法按目标构造证明，向下分配线性上下文，拆张量或单位库存，构造函数，或将函数结论引入余下的子证明。搜索的单位是推导子目标和上下文分割候选，`--work` 为两者之和的上界；`--depth` 为递归规则深度。默认值依次为 18000 和 7。工作界不含解析、一次顶层守恒检查及内核重放。这是有限试探，预算不足可能错过已有的解。

守恒见证选定一个原子，给它权重 1，给其他原子和单位权重 0。张量取权重和，蕴含取结论减前提。若持久声明的权重全为 0，由各条推导规则归纳可知根目标权重等于线性库存权重之和。不相等便能否证目标。单坐标守恒只能识别部分不可证情形。

`-o` 会在得到证明或反证后原子替换指定文件。命令退出 2 或 3 时，终端给出未写证书的回执和输出路径，路径中原有文件仍属于先前的运行。重验时提供原声明及 JSON；核验器检查规范声明的 SHA-256，重新计算每个节点的类型、绑定身份、消费集合及子树，再核对整个证书。声明指纹不含注释、声明次序或可选的手写证明。它绑定定理内容，不提供发布者签名。核验器单独运行只导入 `files.py`、`syntax.py`、`kernel.py` 及标准库。

### 教学用例

| 文件（均在 examples/） | 动手尝试 |
|---|---|
| counter.once / double.once | 交换两张票，然后复现双花 |
| combined.once / shared.once | 为多前提规则分配钥匙、票根；复用营业事实 |
| closure.once / one_use.once / double_function.once | 函数封存资源、消费一次许可证、定位跨支重复调用 |
| package.once / unit.once | 拆封袋，消费空白件，保留另一份资源 |
| production.once | 两步生产合成带中间绑定的证明，仅给库存与工序 |
| refuted.once / unknown.once | 证实凭空出现钥匙不可能，再观察预算停止 |

```sh
python3 ledger.py solve examples/unknown.once --depth 2 --work 200
python3 ledger.py solve examples/production.once --work 4
python3 ledger.py solve examples/refuted.once -o /tmp/my-obstruction.json
python3 verify.py examples/refuted.once /tmp/my-obstruction.json
python3 -m unittest discover -s tests -v
python3 experiment.py > /tmp/once-ledger-observed.json
diff -u evidence/experiment.json /tmp/once-ledger-observed.json
```

完整的原始观测、三份设计参照和阶段记录见 [实验记录](RESEARCH.md) 与 [阶段日志](STAGES.md)。源码、案例、自产实验数据及说明采用 [MIT 许可证](LICENSE)。
