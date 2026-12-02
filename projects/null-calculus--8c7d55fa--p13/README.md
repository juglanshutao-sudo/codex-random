# 空值演算室

查询作者准备改写筛选条件时，可以把旧谓词、新谓词和可空列的候选值交给这个离线 CLI。它逐行回答两个问题：把谓词放进 SELECT 列，三值结果是否相同？放进 WHERE，两边是否保留相同的行？每种差异都有自己的首个反例、原式片段和完整求值树。

## 三十秒复现

在本目录运行。需要 Python 3.10+ 标准库。使用 SQLite 对照和完整测试时，Python 链接的 SQLite 须为 3.39+。

```sh
python3 -B nullcheck.py examples/shipping.json --sqlite
python3 -B nullcheck.py examples/billing.json --sqlite --json
python3 -B -m unittest discover -s tests -v
```

履约日报原来用 `dispatch_hours <= 24`，改写后先判断列非空。四个时效值中，两边均保留 12 和 24 小时。时效为空时，原式为 UNKNOWN，新式为 FALSE。保留这次改写用于报表筛选符合本域的预期；如果导出布尔字段或在两式外面各包一层 NOT，空值行会让结果出现差异。可检查[原始终端记录](evidence/v1.txt)和[嵌入 NOT 的检验](evidence/domain-study.csv)。

## 用自己的谓词

复制一个案例文件，或从标准输入传入 UTF-8 JSON。下面的案例比较“合同币种与发票不同”在空值安全比较和普通比较下的结果。

```json
{
  "title": "合同币种复核",
  "domains": {"booked": ["CNY", "USD", null], "invoiced": ["CNY", "USD", null]},
  "left": "booked IS DISTINCT FROM invoiced",
  "right": "booked <> invoiced"
}
```

```sh
python3 -B nullcheck.py - --json --sqlite < examples/billing.json
python3 -B nullcheck.py examples/shipping.json --require where
python3 -B nullcheck.py examples/payroll-scope.json --require both --sqlite
```

双 NULL 时，左式为 FALSE，右式为 UNKNOWN，两边都滤除。只缺一侧币种时，左式为 TRUE，右式仍为 UNKNOWN。9 个组合中有 5 行表达式不同，有 4 行选行不同。报告中两个最小区分行分别是双 NULL 和仅 booked 为 NULL、invoiced 为 CNY 的组合。[完整 JSON 包含两棵树及计数](evidence/billing-report.json)。

可选字段 `assume` 给出检查前已生效的 WHERE 条件，例如 `hours >= 0`。工具只在其值为 TRUE 的行上判定等价，分别列出因 FALSE 与 UNKNOWN 滤除的数量。零行可比时，两种 `equivalent` 都为 JSON null，任何 `--require` 都返回 1。若实际约束来自 SQL CHECK，须先考虑该数据库对 UNKNOWN 的处理；此字段专指 WHERE 选行。

| 选项或结果 | 含义 |
| --- | --- |
| `--sqlite` | 对全部声明行以普通 SELECT 核对表达式及实际选行，同时验证前置条件 |
| `--json` | 两种判定、全域行数、可比行数、9 格真值计数、各自首个区分行、两侧子树和可选 SQLite 版本 |
| `--max-rows N` | 默认 50,000。可指定 1 到 1,000,000，超限即退出，避免把部分枚举当作结论 |
| `--require expression/where/both` | 指定需要达到的等价条件；不设时，发现反例也正常输出并返回 0 |
| 退出码 | 0 成功；1 指定断言未满足；2 输入或参数错误；3 SQLite 复核失败 |

## 语义与最小行

`domains` 每列给出一个非空、无重复的有限集合。各列独立做笛卡尔积。先按小写 ASCII 列名字典序排列列，再按 NULL 优先、整数升序或文本 Unicode 码点序排列值，最后按整行字典序枚举。报告中的序号从 1 开始，在前置筛选之前编号。“最小”指在这套可复现的全序下最早的区分行。即使调整 JSON 字段和值的书写顺序，反例仍然一致。没有列时，常量在唯一的空行上检查。

- 标量包括已声明列、64 位有符号整数、单引号文本和 NULL。文本内用两个连续单引号表示一个单引号。比较采用区分大小写的二进制顺序，不做区域规则或类型转换。同列非空值以及一次比较内参与的非空类型必须一致。
- 谓词支持 `= <> != < <= > >=`、`IS [NOT] NULL`、`IS [NOT] DISTINCT FROM`、`[NOT] BETWEEN … AND …`、含至少一个标量的 `[NOT] IN (…)`。可使用 TRUE、FALSE、NULL 作为谓词。括号谓词支持 `(谓词) IS [NOT] TRUE/FALSE/NULL`。
- 关系谓词优先于 NOT，随后是 AND、OR。括号给谓词分组。裸整数或文本不能充当谓词。ASCII 列名以字母或下划线开头，后续可含数字，大小写不敏感。关键字不可作列名。
- 当任一侧为 NULL，普通比较返回 UNKNOWN。FALSE AND UNKNOWN 为 FALSE，TRUE OR UNKNOWN 为 TRUE。IN 按各候选与左项的相等测试作三值 OR，BETWEEN 等价于两个闭边界比较作三值 AND。子树展示所有操作数，表达逻辑依赖，不推断数据库物理求值次序。
- 相等结论只覆盖输入域及其前置条件。若某个业务值缺席，命令没有检查它。最多 32 列、每式 4096 字符/180 记号、每输入文件 1 MiB。范围仅含单行、同类型、确定性谓词，不含 JOIN、子查询、函数、日期、浮点、COLLATE 或整条 SQL。

`grammar.py` 先建立受限语法树并检查类型，`evaluator.py` 独立计算三值。`oracle.py` 仅依语法树中的运算符生成带括号的固定结构 SELECT，列名映射为内部编号，标量通过参数绑定。SQLite 在内存中的单行 CTE 上投影每个谓词，并用 EXISTS 包裹真实 WHERE 读取选行结果。SQLite 对照与主评估共享语法树；单元测试还把固定语料的原始表达式直接交给 SQLite 独立解析，以覆盖优先级误差。设全域有 R 行、语法树共 S 个节点，求值时间为 O(R × S)，枚举流式进行，保存计数和最多两个反例。

## 按业务场景复核

| 文件 | 要验证的改写 | 在本例声明域得到的结果 |
| --- | --- | --- |
| [shipping](examples/shipping.json) | 加非空保护，继续用于导出字段 | 1 行真值差异，0 行选行差异 |
| [billing](examples/billing.json) | 空值安全币种不等改为普通不等 | 5 行真值差异，4 行选行差异 |
| [blocklist](examples/blocklist.json) | 从国家屏蔽名单删除 NULL | 2 行从 UNKNOWN 变 TRUE |
| [range](examples/range.json) | 库存闭区间拆成两次比较 | 两种等价均成立 |
| [payroll-scope](examples/payroll-scope.json) | 非负工时中省去下界判断 | 5 行中 3 行可比，两种等价均成立 |
| [empty-scope](examples/empty-scope.json) | 前置条件排空工时域 | 无可比较行 |

错误路径可运行 `python3 -B nullcheck.py examples/billing.json --max-rows 8`，应返回 2 并指出声明域含 9 行。断言路径可运行 `python3 -B nullcheck.py examples/shipping.json --require expression`，应返回 1，同时保留完整报告。

## 实证与使用依据

[版本检验、实验命令与剩余边界](evidence/validation.md) · [三项相关作品、语义来源与实际使用场景](evidence/sources.md) · [MIT 许可证](LICENSE)。

[独立评审、问题处理与复验](reviews/README.md)
