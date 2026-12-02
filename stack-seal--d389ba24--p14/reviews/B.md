# stack-seal · 独立评审 B

被审版本为批次 20261201-d389ba24 的冻结提交 `74822316803e9bf0807d4fc2195f5d47863d6798`。评审者 /root/review_b 未参与实现。以下命令在项目目录下执行，采用 Linux、CPython 3.12.14；证据和试验产物分别在 evidence 与独立临时目录。项目顶层 Python 文件按名排序、串联文件名、NUL 与原始内容后的 SHA-256 为 `52dcc114eb58bc5ac47dc82b17bb1ed5eaa1e07ca00d864416805ac6eeaae2ce`。

## 核心实现、交互与交付

运行 `python -B -m unittest -v`，8/8 通过，覆盖同词多次类型实例化、位置报错、入口检查、步骤预算及小程序有限枚举。检查逻辑：调用合同经 freshening，同一输入/输出关联保留，条件的两条分支从同一剩余栈推断，合一检查高度和元素类型；运行时采用显式帧。

```sh
python -B seal.py check examples/choose.seal
python -B seal.py run examples/choose.seal
python -B seal.py run examples/thermostat.seal --input '[18,20]'
python -B seal.py check examples/rejected.seal
python -B seal.py run examples/choose.seal --steps 1
```

合同给出两个同型值加 Bool 取其一，程序产出 [13, true]。温控返回 [20]。分支不等高在 2:3 退出 2，预算超限在 3:3 退出 2。README、可独立运行的样例和反例齐全。

## 可复现范围缺陷

```sh
python -c "from pathlib import Path; Path('/tmp/b-flat.seal').write_text('1 '*1000+'drop '*1000+'42')"
python -B seal.py run /tmp/b-flat.seal
```

这段合法、无括号或分支嵌套的 2001 步程序应还原栈后输出 [42]；冻结版返回 2 和 `maximum recursion depth exceeded`，还未耗尽默认 100000 步。同结构 500 个入栈、出栈可执行。仅提“极深嵌套受限”不足以覆盖普通平坦输入。建议把栈结构遍历和必要的比较改为迭代，或明确栈深范围、给出定位与边界测试，避免让实现的递归阈值成为隐藏语言规则。待复验。
