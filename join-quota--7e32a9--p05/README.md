# Join Quota

在执行 CSV 等值连接前计算准确的输出行数，并列出同时在两表中重复的键。用它可以先看清哪些客户、地区或批次形成意外乘积，再决定应去重、扩大键还是接受多对多。

dplyr 的文档明确指出，用户往往没有预料到两个输入都按同一键重复，多对多会使输出行数迅速增长。这里把这一问题转换成可以在连接前执行的预算检查。示例文件是自制数据。 [dplyr mutate-joins](https://dplyr.tidyverse.org/reference/mutate-joins.html)

## 运行

使用 Python 3.11 或更高版本，运行时只用标准库。下列命令在本目录执行。

```sh
python3 join_quota.py examples/orders.csv examples/rates.csv \
  --key account=customer --key region=market --join left --max-rows 8
```

此例会报告左连接 9 行，并以状态码 2 退出。键 `["A", "East"]` 左侧 2 条、右侧 3 条，产生 6 行。相对于该键较大的输入组，多出 3 行。将预算调为 9 时通过。加入 `--json` 可保存审计结果，`--top 0` 会隐藏逐键见证，计数保留。

- `--key LEFT[=RIGHT]` 可以重复，每一项指定两表中配对的一个字段。表头包含等号时，用 `--key-pair LEFT RIGHT` 显式传入两边的完整字段名。两种写法可以混用。
- `--field-size-limit N` 设置 CSV 单字段的最大字符数，包括非键字段。CPython 默认 131,072。含大字段的文件可按需调高。
- 默认逐字符比较，`01`、`1`、`A`、`a` 均为不同值。 `--normalize strip-casefold` 统一处理首尾空白和 Unicode 大小写。
- 默认 `--nulls never`，任一标准化键字段为空时，该行只会出现在适用的外连接输出中。 `--nulls equal` 把空字段作为普通空字符串，仍按完整复合键匹配。含引号的空字段和无引号空字段语义相同。
- `--witness-lines N` 为每个见证键提供至多 N 个原始记录行号。 多行引号字段按记录的首行定位。启用时每键额外最多存 N 个行号。
- `--separator tab` 和 `--separator semicolon` 支持两表使用同一种分隔符。输入使用带或不带 BOM 的 UTF-8，必须有表头。重复列名、不规则字段数和缺少键列均返回错误。
- 四种连接的计数总会输出。 `--join` 选择应用预算的连接，`--max-rows` 含边界。状态码 0 表示正常，1 表示输入读取错误，2 表示超过预算或命令行参数无效。参数格式问题会写到标准错误，预算结果仍写到标准输出。
- 报告包含标准化后的键值。将报告留在适合原始数据的访问范围内。

## 方法和边界

对每个可匹配的复合键分别计数，内连接按组累加 `左条数 × 右条数`。左、右和全外连接再计入相应侧的未匹配行。内存主要随不同键数量增长，见证先按额外行数排序，然后按组输出量降序及键值升序打破并列。较大组是可复核的比较基线。配额判断使用精确整数，文本报告不依赖实际连接结果的存储空间。

此工具适用于 CSV 文本等值连接。数据库或表格库可能采用隐式数值转换、其他排序规则或不同的空值约定。运行时没有磁盘溢写机制。最终连接使用不同语义时，应以其引擎的实际行为为准。

## 参照

本轮读取了以下维护者文档，并分别核对相关概念。验证采用 Python 自带的 SQLite。

- dplyr 记录了意外多对多、`relationship` 检查和 `na_matches` 策略。Join Quota 用逐键见证定位这类问题。 [dplyr](https://dplyr.tidyverse.org/reference/mutate-joins.html)
- Polars 的 `validate` 可检查连接关系，`nulls_equal` 控制空值比较。这里的配额是对最终连接行数的上限，与基数类别互补。 [Polars](https://docs.pola.rs/api/python/stable/reference/dataframe/api/polars.DataFrame.join.html)
- pandas 的 `validate` 可检查一对一等关系，`indicator` 标记输出来源，文档也明确双方空键可能匹配。这里汇报输入行层面的匹配和未匹配数量。 [pandas](https://pandas.pydata.org/docs/reference/api/pandas.merge.html)

## 复现

```sh
python3 -m unittest -v
```

V0 用固定种子生成 64 对复合键输入，以 SQLite 真实连接的行数为独立对照。两种空值策略及四种连接共 512 次对照。V1 串接 CSV 输入、CLI、见证、预算、JSON，并验证 Unicode 规范化、引用符、多行字段、非法记录和退出状态。原始命令结果见 [验证记录](evidence/v1.txt) 和 [示例报告](evidence/example.json)。

V2 处理了独立评审发现的两处输入边界，加入字段尺寸配置和无歧义的键参数，见 [修正记录](evidence/v2-review.md)。

V3 的深化目标是让见证能直接定位源文件记录。新增可选物理行号，并用包含多行字段的合成输入核对定位。见 [新增验证](evidence/v3.txt)。当前等待独立评审和复验。
