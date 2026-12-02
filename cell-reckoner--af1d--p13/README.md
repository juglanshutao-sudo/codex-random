# Cell Reckoner

生产排程表新接四批装配任务，还能挤出多少小时？Cell Reckoner 从 CSV 导入这个单表模型，逐次接受公式或数值修改，列出重算的单元格和复用的缓存。误把包装工时写成由总工时倒推时，余量变成 `#BLOCKED!`。检查余量可以看到它指向哪个总计，以及需要修复的具体环。

## 三分钟回放

需要 Python 3.10+、标准库和支持同目录硬链接的文件系统。仓库中验证版本为 Python 3.12。在本项目目录执行。每次创建新的临时工作目录即可重复运行。

```bash
run_dir=$(mktemp -d)
python -B reckon.py import-csv examples/capacity.csv "$run_dir/base.json"
python -B reckon.py inspect "$run_dir/base.json" D7
python -B reckon.py run "$run_dir/base.json" examples/proposal.jsonl --save "$run_dir/review.json"
python -B reckon.py inspect "$run_dir/review.json" D7
python -B reckon.py run "$run_dir/review.json" examples/repair.jsonl --save "$run_dir/fixed.json"
python -B reckon.py inspect "$run_dir/fixed.json" D7
```

初始余量 6 小时。增单后余量归零，此次实际访问 C2、D2、D5、D7，另外 20 个已存单元格直接复用。第二次编辑后，D7 读取了出错的 D5，D5 又与 D4 互相依赖。以每批 0.4 小时的实测包装速率修复公式后，总工时为 62，余量为 2 小时。这里的排程和速率是构造的演示数据。[终端实录](evidence/capacity-session.txt)

## 自己的表与编辑流

CSV 使用 UTF-8，可带 BOM。A1 对应第一行第一列，支持带逗号及换行的引号字段。空字段为空格，十进制数及科学计数法转为数值，以等号开头的字段解析为公式，其他字段保留文字。JSON 工作簿的结构如下。编辑流内的数字字符串作为文本保留，数字应直接写成 JSON 数字。

```json
{"format":"cell-reckoner/1","cells":{"A1":8,"B1":"=A1*2"}}
```

每行 JSONL 是一组同时提交的修改，`null` 或空字符串清空地址。可增加 `note` 记录业务原因。下面一行将 B4 和 C4 一起更新。

```bash
echo '{"set":{"B4":0.6,"C4":22},"note":"time study"}' | python -B reckon.py run "$run_dir/fixed.json" - --json
python -B reckon.py show "$run_dir/fixed.json" --json
python -B reckon.py inspect "$run_dir/fixed.json" D5 --json
python -B -m unittest -v
```

`run --json` 每步输出一个对象。`edited` 是源内容实际改变的地址，`edges` 是公式增删的输入边，`order` 是实际访问顺序，`updates` 给出前后值及是否改变，`cycles` 是本步访问到的强连通环组，`reused` 是当前表中复用缓存的已存地址数。相同源值的重复编辑会产生空轨迹。无 `--save` 时可试算。指定该参数后，程序在整个编辑流成功后发布新文件，同名文件会收到错误。重新打开时由保存的源值和公式重建全部状态。

`inspect` 可检查任意合法地址。输入边从当前公式指向它引用的格子。若所选地址被错误阻断，`path` 沿这种边走到根错误；遇到环时，`cycle` 列出能逐边验证的闭环，`members` 给出该强连通分量的所有成员。一个分量可能有多个环。检查器给出一个确定的闭环，附上选中地址到该环的路径。

## 同一个余量背后的两个故障

另一份排程把装配并行线数 F2 填成 0，又把返工时间 G4 设成了包装总时长 D4 的 10%。两个问题都能阻止 D7 出数。沿首因检查时会先看到 D2 除零；加上 `--all-causes` 则同时找到 D4 与 G4 的环。在上面创建的目录中运行以下命令。

```bash
python -B reckon.py run "$run_dir/base.json" examples/two-errors.jsonl --save "$run_dir/audit.json"
python -B reckon.py inspect "$run_dir/audit.json" D7 --all-causes
echo '{"set":{"F2":2}}' | python -B reckon.py run "$run_dir/audit.json" - --save "$run_dir/lanes.json"
python -B reckon.py inspect "$run_dir/lanes.json" D7 --all-causes
echo '{"set":{"G4":"=B4*C4*0.1"}}' | python -B reckon.py run "$run_dir/lanes.json" - --save "$run_dir/complete.json"
python -B reckon.py inspect "$run_dir/complete.json" D7 --all-causes --json
```

实际回放中，根因数依次为 2、1、0。以两条装配线和一小时返工量重算后总工时为 41，余量为 23。[双故障实录](evidence/multiple-causes.txt)

诊断沿当前已出错的输入边广度优先遍历。每个独立错误地址、每个环组各保留一次；相同错误码出现在不同地址时会列出两项。每项的 `path` 是到达该来源地址的最短路径，若路径进入较大的环组，`entry_to_cycle` 给出从入口到闭环证据的路段。诊断只列出工作簿中已出现的错误值。单个公式内部尚未执行的后续运算，在修复其首个错误后才可能出现新的本地错误。

## 公式与边界

| 写法或条件 | 语义 |
| --- | --- |
| `=-(A1+2)*B1/4` | 标准乘除优先、加减左结合，支持正负号、括号及不区分大小写的 A1 地址 |
| `=SUM(D2:D4, C1, 2*B1)` | SUM、AVERAGE、COUNT、MIN、MAX 接受一个以上参数，可嵌套。矩形两端可反向书写，重叠位置按出现次数参与计算 |
| 空地址或文本 | 直接引用保留空值或文本。算术把空值当作零，文本产生 `#VALUE!`。聚合跳过空值和文本；无数值时 COUNT、SUM、MIN、MAX 返回 0，AVERAGE 返回 `#DIV/0!` |
| 非法公式 / 除零 / 非有限数值 | 分别为 `#PARSE!`、`#DIV/0!`、`#NUM!`，其下游为 `#BLOCKED!`。仅计算时遇到的第一个根因进入路径 |
| 范围与精度 | 单工作表，最大地址 XFD1048576；每个公式最多 8192 字符、200 个词元、总计 10000 个展开的范围位置。算术和聚合使用 Python 数值运算及 binary64 小数，AVERAGE 以精确分数累加后转为浮点数，避免平均前先溢出。财务舍入、数组溢出、跨表及 XLSX 导入超出本版范围 |

源单元格或文件格式错误使命令以状态 2 退出。公式错误可以保存，供之后查明和修复。每次重开都是冷启动。大量相互覆盖的范围将产生大量依赖边，适用负载是可审计的小型模型。

## 实现与校验

解析器递归下降生成表达式树，在编译时登记包括空白位置在内的输入。引擎仅替换已变公式的边，用反向索引访问其传递下游，再将这部分图逐个强连通分量求值。两次迭代 DFS 避免长依赖链触及 Python 的递归深度。环内选取基准节点，按反向边求到达它的路线，从一条实际输入边构造闭环。排序使同一输入的证据可复现。图遍历针对受影响的地址及相关输入边，计算范围聚合时仍需读取范围中的每个位置。

验收覆盖手算结果、非同一路径上的环成员、逐边验证证据、替换旧依赖、访问过的空地址、清除错误和跨进程恢复。固定种子的 125 次编辑在每步比较保留缓存的工作簿与重新从源构造的工作簿。两条路径共享公式实现，单独的手算断言检查语言语义。[验收约定](ACCEPTANCE.md) · [引擎测试](test_reckoner.py) · [命令行测试](test_cli.py)

## 工程参考与使用依据

| 查阅对象 | 观察与采用的设计 |
| --- | --- |
| Microsoft Excel | 官方重算文档区分传递脏标记与实际计算链。这里把两阶段体现为反向闭包和实际访问轨迹，便于从终端检查本次编辑的代价。[Excel Recalculation](https://learn.microsoft.com/en-us/office/client-developer/excel/excel-recalculation) |
| HyperFormula | 官方示例中，100 个逐行增大的范围会产生 5050 个直接依赖，项目用范围节点复用前缀。这里采用有上限的显式范围，所有地址可逐个核对，重复出现的位置只存一条输入边，同时保留聚合中的计数重数。[Dependency graph](https://handsontable.com/docs/hyperformula/guide/dependency-graph.html) |
| LibreOffice Calc | Detective 的 Trace Error 把出错的先行单元格与所选格用箭头连起来。本项目提供可复制的首因路径及闭环证据。依照 Detective 的多来源追踪工作流，`--all-causes` 还能列出其他分支上的当前错误，逐个修复后可观察根因数量的变化。[Trace Error](https://help.libreoffice.org/latest/en-US/text/scalc/01/06030600.html) |

**实际工作流。** Microsoft 支持文档示范了总计公式把自身包含在范围中的错误，建议检查引用并逐次修正。HyperFormula 的一个 2.4.0 用户报告则记录了清空一个格子后错误没有随之消失，维护者给出整表重算或重新设置公式的临时办法。报告涉及数组溢出。本项目据此推导出标量模型的测试要求，即编辑、清空或修复后，按依赖更新的结果应与冷重建一致。排程示例用于复现这一检查流程，没有针对上述第三方问题做兼容性验证。[Microsoft 循环引用排查](https://support.microsoft.com/en-us/office/remove-or-allow-a-circular-reference-in-excel-8540bd0f-6e97-4483-bcf7-1b49cd50d123) · [HyperFormula issue 1287](https://github.com/handsontable/hyperformula/issues/1287)

源代码、测试和演示数据均按 MIT 授权。运行无需联网或安装第三方库。[LICENSE](LICENSE)

[独立复验](../_lab/batches/20261201-af1d1e5384/reviews/P13-final.md) · [本批运行验证](../_lab/batches/20261201-af1d1e5384/verification.md) · [批次交付报告](../_lab/batches/20261201-af1d1e5384/report.md)
