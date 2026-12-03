# P15 终审 · 输出恢复与证明来源

2026-12-03 UTC，46a96c784edf4654e691f8911cd9fce6d61c7ec9，CPython 3.12.14。项目目录对冻结提交的 git diff 为空，独立临时副本的 41 个文件逐一匹配 Git blob 哈希。查阅 press.py、output.py、provenance.py 及三组测试。以下命令在独立临时副本内执行。

## 原覆盖问题

先以 `python -B press.py build examples/triangle.pres --out ../protected.json` 构建指数 3 的档案，随后切成平凡子群并指定不存在的图形父目录：

```sh
python -B press.py build examples/triangle.pres --subgroup --out ../protected.json --dot ../absent/x.dot
```

退出 2，父目录和目标图均未生成。原档案仍是指数 3，前后 SHA-256 同为 7e1af0895948d0a6d37560f564a167aa823b0d8053404e8ead77ff5c4105ed78。换成可用的 ../good.dot 再运行，指数变成 6，新 SHA-256 为 a3a25855ed19caa5fc08dc6e077b8b55380704cb5bc1d4412cc790b7f0073838。DOT 的 12 条带字母有向边逐条符合新 JSON，verify 报 25 个历史事件、16 个分配行、闭合。原触发及正常重试均通过。补充运行发布测试，包括刻意使第二次替换抛出 I/O 错误时恢复原档和清理临时文件。普通 I/O 失败路径得到检验；未测试突然断电或外部进程任意写入。

## 证书解释与归档兼容

直接读取首轮生成的 triangle 旧档，分别执行 `press.py explain ARCHIVE 10` 和 `press.py explain ARCHIVE 10 --ancestry`。单步与后者的末项相同。第 5 步 4·t=5 和第 8 步 6·t=7 在第 10 步反读为 5·T=4、7·T=6；其起点通过第 6、9 步分别并入类 1，因此第 10 步迫使 4=6。直接依赖为 [5,6,8,9]，递归展开为有序的 1–10；第 9 步确实提供 s、t、s、t 四段正向箭头。请求第 0 步退出 2 并解释合法范围。

重建首轮的自造五边形群 `r⁵=f²=(rf)²=1, H=〈f〉`。对全部 24 个事件逐一调用 explain，不借用源码中的 History 类。对输出每条箭头，根据定义号、正反方向和原始边复算三个字段，再按所列归并事件将原始两端推到所称活类；所有字段一致，依赖号均小于当前步。最后一步祖先展开包含 24 步。继续以独立模 5 右作用核对长度 0–5 的 1,365 个词终点，均一致。改坏第 1 个定义号后，即便只请求解释末步，命令也以 2 拒绝错误档并定位第 1 步。自由群限为 4 行，XX 的终点和成员判定仍为未知。

`python -B -m unittest -v test_press test_export test_provenance` 共 15 项全部通过。原归档覆盖缺陷已关闭，新增解释可在冻结旧归档和独立非交换实例上追溯；限定在普通文件系统错误和可审阅规模的有限历史内，无未闭项。
