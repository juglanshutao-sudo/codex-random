# 终端能力谱

修改一份共享 terminfo 配置后，哪些终端会收到不同的控制串？终端能力谱将两份源各自编译到临时数据库，按主名或别名比较实际可用的布尔、数值和字符串能力。发布评审可以在同一份报告里看到受影响的查询名、旧值、新值以及源里的继承和取消声明。

## 快速体验

需要 Python 3.9+ 与 ncurses 的 `tic`、`infocmp`，验收另用 `tput`。在本目录运行：

```sh
python3 run.py examples/before.ti examples/after.ti
python3 run.py examples/before.ti examples/after.ti --term ci-site --term ci-kiosk --cap cols --cap bel --json
```

发布前后的串口配置包含 7 个查询名。共享列数由 80 改为 132，`ci-site` 继承到新列数，同时失去响铃。`ci-kiosk` 原来就固定 80 列、取消响铃，因此生效值一致。其余行还列出新增和移除的名称。完整屏幕输出见 [串口演示](evidence/demo.txt)。

## DEC 实例

第二组样本保存本机 ncurses 6.5.20250216 数据库的完整 VT100、VT102 描述。模拟部署把 `ci-station` 的父条目由 VT100 切到 VT102。`ci-desk` 是该工作站的查询别名，`ci-locked` 本地取消编辑。两份输入均已展开真实父条目，可离线复算。

```sh
python3 run.py examples/dec/before.ti examples/dec/after.ti --term ci-desk --term ci-locked
python3 -B -m unittest discover -s tests -v
```

工作站增加单字符删除、行删除、行插入及插入模式进出五个控制串；锁定端的五种结果仍为缺失。测试用另一对临时库直接调用 `infocmp -d -A … -B …` 比对能力集合，另用 `tput -T` 检查全部五项的原始字节和退出状态。查看 [DEC 结果](evidence/dec.txt)、[原生命令输出](evidence/native.txt) 和 [测试实录](evidence/tests.txt)。

用 `python3 examples/capture.py /tmp/dec-profiles` 可从本机当前数据库重新捕获。生成内容随已安装的 ncurses 数据和搜索路径而异。VT 描述的授权见 [数据版权](examples/dec/COPYRIGHT)。

## 一项能力为何传播或被挡住

```sh
python3 run.py examples/dec/before.ti examples/dec/after.ti --term ci-desk --term ci-locked --cap dch1 --explain
```

在这次迁移中，`ci-desk` 指向 `ci-station`，后者的 `use=vt102` 带来 `dch1=\E[P`。从锁定端也能沿两层 `use` 找到同一个控制串，但起点先声明了 `dch1@`。在独立编译库里，`tput -T ci-desk dch1` 得到字节 `1b 5b 50`，`tput -T ci-locked dch1` 返回 1 且输出为空。[路径报告](evidence/trace-dec.txt) · [原始字节](evidence/dec-bytes.txt)

`--explain` 为每个选中能力列出双方编译值和声明路径。未传 `--cap` 时展示此次比较中至少对一个选中名称发生变化的能力。每条边保留源里写出的父名及解析后的主名。菱形继承中，同一祖先可能在一条路径上被覆盖、另一条路径上仍可到达；报告分别留一条最短见证路径，同长度按源中 `use` 顺序选择。遇到多个可见候选时，报告显示各声明和 ncurses 编译结果，来源有歧义时保留所有候选条目。

## 用于自己的两次发布

```sh
python3 run.py old.ti new.ti --term xterm-kitty --cap Tc --cap colors
python3 run.py old.ti new.ti --json > report.json
```

- 两个位置参数各接受一份源文件。需要多个输入片段时，把同一版的条目放进一份文件，包含全部 `use=` 引用目标。每侧至少有一个条目。整份输入先编译并校验引用。指定查询名时，每侧仅对这些名称解析到的不同主条目各调用一次 infocmp；不在查询集内的错误父项或循环仍会阻止生成报告。工具在临时位置读取拷贝并调用 `tic -x`，逐侧验证引用闭包；引用本机存在但源内未声明的 `xterm` 也会报错。
- 默认比较两侧所有查询名的并集。`--term` 和 `--cap` 可重复。能力过滤同时显示相等值、缺失与空字符串。空字符串写作「」，JSON 中对应 `""`，缺失对应 `null`。布尔启用对应 `true`，数字以整数输出；控制串使用 infocmp 转义，不会向终端发送。
- `added` 和 `removed` 表示名称出现或消失，`retargeted` 表示同一名称现在指向另一个主条目，即使能力相同也单独标出。其余状态按所选能力判断。受影响统计以查询名计数，报告的 before、after 主条目可用于识别别名。
- `source_context` 保留到达的主条目、声明中的 `use` 顺序、别名解析及被比较能力的本地字段；这些声明供解释传播路径。最终值按编译库计算，多个父项的优先级由 tic 决定。源注释、等效转义或字段排序的改写一般不会改变结果。
- 成功退出 0，包含变化时同样返回 0。无法读取输入、重复名称、未声明父项、循环依赖和可能丢弃字段的编译诊断均返回 2，stderr 带阶段信息。单词描述产生的旧版本别名兼容提示保存在报告的 diagnostics 中。执行使用临时数据库，完成或报错时清理。
- 软件验证的是 ncurses 对条目的解释。它不验证仿真器、串口设备或 tmux 运行时设置；部署到其他 ncurses 版本时应在那里复算。名称支持以字母、数字、下划线、点、加号开头，后续也可使用连字符。

[需求证据、三项外部作品与原生工具参照](docs/research.md) · [研发记录](docs/stages.md)

[本项目独立初审、修正与终验](../_lab/batches/20261202-4870ed28/reviews/P08.md) · [批次展览与完整性核验](../_lab/batches/20261202-4870ed28/report.md)
