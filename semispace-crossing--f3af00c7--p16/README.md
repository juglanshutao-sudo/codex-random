# 翻堆时刻 · Semispace Crossing

本项目 V3 已通过独立复验。[审查报告与受审版本](REVIEW.md)

把一个值通过菱形左支写进共享尾对象，再沿右支读出来。中途对象会搬家两次。这个离线解释器让你逐条检查旧地址、新地址、根、字段与仍然成立的别名。

## 开始

在本目录运行，使用 Python 3 标准库，已验证 Python 3.12.14 / Linux。无需安装依赖。

```sh
python3 crossing.py examples/crossing.heap --capacity 20 --verify
python3 crossing.py examples/transit.heap --capacity 6 --verify --json
python3 crossing.py examples/recovery.heap --capacity 6 --keep-going --verify
python3 audit.py examples/transit.heap examples/transit.json --capacity 6
python3 -m unittest discover -s tests -v
```

第一条生成完整回放。第一次回收使占用从 12 字降到 10 字，丢弃的自环消失，菱形两侧仍指向一个尾对象。通过左支把 0 改成 73，右支随即读回 73。再次翻区并新建一个包装对象后，仍能读到 73。[实际回放](examples/crossing.txt)

第二条显示分配参数独自保活一个对象的现场。JSON 里的第一条复制事件来源为 `argument 0`。第三条故意制造空间不足，恢复被移交的根后继续执行，丢根并重新分配，恰好占满半区。含有程序错误的运行返回 2。默认遇错停止，`--keep-going` 保留诊断并继续执行。[参数移交记录](examples/transit.json) · [满堆与恢复](examples/recovery.txt)

## 写一个堆程序

格式为 UTF-8，每行一条指令，以空白分词，井号引出注释。用 `-` 作为文件名可读标准输入。根名使用 ASCII 字母、数字和下划线，以字母或下划线开头。整数可带负号，`$r` 读取根，`$r.1.0` 从根沿下标 1、0 读取。字段下标从 0 起。

| 指令示例 | 行为 |
| --- | --- |
| `alloc tail 0 8` | 在连续空间分配，写入两个整数，将根 tail 绑定到新对象。空对象也占一个头字。 |
| `alloc box !tail` | 将 tail 作为待写入字段移交，先解除根，再按需收集。回收期间把该参数作为临时根并重写地址。 |
| `bind other $box.0` | 给现有对象增加或替换一个根名。根必须持有引用。 |
| `drop other` | 移除一个根。对象是否死亡取决于其余根和字段。 |
| `write $box.0 1 42` | 写入对象的指定字段，可以改变字段的整数／引用标签。 |
| `read $box.0.1` | 输出整数或带 @ 前缀的当前物理地址。 |
| `alias $box.0 $box.0.0` | 两个表达式都指向对象时，输出是否为同一个对象。 |
| `gc` | 无条件翻区，记录来源、复制／转发复用、扫描与尾指针。 |
| `graph` | 从按字典序排列的根展开有序字段图，以首次访问顺序给节点编号。 |

`alloc` 先对所有实参取值，再移交指定根。只有 `!name` 会在分配前释放名字。普通目标名在成功分配后才绑定，重绑定时其旧值在本次收集中仍是根。重复使用同一个移交根能生成两个别名。参数非法时堆与根保持原状。对象单独就超过半区容量时直接报错。收集后仍放不下时，已经发生的搬迁有效，恢复被移交的根并保留原有可达图。

## 读回放

半区 A 占用地址 `[0,C)`，B 占用 `[C,2C)`，容量单位为解释器定义的字。对象占一个头字及每字段一字。打印的 `@0` 指向对象，整数 `0` 即便等于地址也不会被追踪。

在新半区，已完全扫描的区域为 `[base,scan)`，待追踪的副本为 `[scan,free)`。每次首次遇到旧对象，复制整个对象并把旧头改成转发头，后续引用命中同一个目的地址。两个游标相遇时，根和新半区的所有活动字段都已重写。自环、共享与深链用同一循环处理。

`--json` 输出每条指令的结果、根地址、占用、错误，以及触发收集时的移动表和每个游标事件。最后附可达图，启用验证时另附通过审计的回收次数与事件总数。有序字段中 `{"int":0}` 表示数值，`{"ref":0}` 表示图中编号 0 的对象；编号只对当前图有效。

## 独立重读一次收集

`audit.py` 读取原程序和已经落盘的 JSON 回放。它用稳定对象编号、根及待写入参数独立重放指令。每次收集前，它从旧对象编号到物理地址的账本出发，预测按照根名、实参及字段顺序首次发现的对象队列，计算各副本应占用的连续地址与游标。依次核对每个 copy、reuse、scanned 事件、来源、转发表、根和读取结果。重放含错误的完整程序时，加上与原运行一致的 `--keep-going`。成功返回 0；发现差异返回 2，指出原程序行与 JSON 字段路径。

```sh
python3 crossing.py examples/crossing.heap --capacity 20 --json > crossing.json
python3 audit.py examples/crossing.heap crossing.json --capacity 20
```

例如，身份探针先后读同一个根，输出 `@2` 和 `@22`。末次结果若改成同区另一对象 `@20` 或旧区 `@2`，审计都会在第 5 行给出期望地址 `@22`。运行时的 `--verify` 还直接读取旧区每个活动对象的实际转发头，并比较实现与模型每条指令后的对象图与地址。文件审计能检查报告记录的事实，访问不到原进程的内存。[五行身份探针](examples/identity.heap) · [篡改后的逐项诊断](evidence/v3-audit.txt)

## 依据与范围

这项教学工具面向想区分对象身份与物理地址的读者。单看搬迁表无法判断后续写入是否通过其他路径可见，因此示例在搬迁后继续真实读写。难点是同一对象只复制一次、数字与指针分开、分配期间的临时引用可被更新。

- Cheney 的线性扫描与转发地址构成收集核。本项目使用 Python 模拟字与标签，未实现机器字编码，也不测量原生收集器吞吐。[A Nonrecursive List Compacting Algorithm](https://bernsteinbear.com/assets/img/cheney.pdf)
- SICP 的逐步根搬迁启发了游标和来源记录。这里同时支持可变字段数、别名观察与失败恢复，输入为小型堆操作语言。[SICP §5.3.2](https://sicp.sourceacademy.org/chapters/5.3.2.html)
- PLAI GC2 的可变根和分配时临时根契约用于设计 `!name`。这里只实现显式根与强引用，未接入 Racket 的 mutator 或调用栈。[PLAI GC2 Collector](https://docs.racket-lang.org/plai/gc2-collector.html)

可达性以当前命名根和分配参数为边界，收集为停顿式单线程过程。执行轨迹保存在宿主内存，规模随指令、根快照和转发事件增长，适合教学回放。每次收集扫描存活字和根，根排序还需额外开销。`--verify` 每步额外构造两份规范化可达图，适合验证小程序。

## 实现与验证

`semispace.py` 实现两块定长半区和实际转发槽。`oracle.py` 使用稳定对象编号、字典和显式标记清扫独立重放。`crossing.py` 比较每步可达图、占用、成功／失败及读取与别名观测，输出文本或 JSON。代码与例程按项目内 [MIT 许可](LICENSE) 提供。三份参考资料保留各自权利。维护与开发负责人为本批次 P16，工作目录为当前项目目录。工具为 Python 标准库与 unittest，运行全部离线。

[V0 至 V3 开发与复核记录](evidence/iterations.md) · [18 项测试结果](evidence/v3-tests.txt)
