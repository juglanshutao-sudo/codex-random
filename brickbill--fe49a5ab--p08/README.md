# Brickbill · 按颜色配齐一个 LDraw 模型

输入积木模型、可采购零件号目录和手头库存，导出每种颜色需要多少件、还差多少件。拿到清单后，可以按零件号追到每一次引用的文件名和行号。适合把模型交给他人备料，或核对重复子装配的用量。

## 从模型到采购表

在本目录使用 Python 3.10+，无外部依赖。实际验证环境为 Linux CPython 3.12.14。查看帮助可运行 `python3 brickbill.py -h`。

```sh
python3 brickbill.py examples/6801-1.mpd --catalog examples/6801-parts.txt --format csv -o rocket.csv
python3 brickbill.py examples/dock.mpd --catalog examples/dock-parts.txt --stock examples/dock-stock.csv --trace 3004.dat
python3 -B -m unittest discover -s tests -v
```

第一条命令处理 LDraw 官方模型库中 Willy Tschager 制作的 Rocket Sled。全模型含火箭橇和人仔两个子模型。打开 [实际导出的采购表](evidence/rocket.csv)，可以看到 23 个零件号与颜色组合，共 28 件，其中橇体 17 件，人仔 11 件。人仔的手与手臂在原模型中是分开的引用。计数按照作者的装配层次，实际购买的包装单位须另行确认。[原始模型](examples/6801-1.mpd) · [来源与许可证](examples/CAreadme.txt)

第二条命令按白、蓝、红三种颜色核对双支架。两边各需要两个 3004.dat，蓝色现有一个，红色现有三个。所以只需再备一个蓝件。JSON 中有四条路径，红色第一件依次经过 dock.ldr 第 3 行、stand.ldr 第 6 行、foot.ldr 第 10 行。行号均自整个输入文件第一行起算，大小写统一为小写。[完整清单及来源](evidence/dock.json)

## 给自己的模型备料

- `--catalog` 接受 UTF-8 文本（每行一个可作为实体备料的文件名，# 开头为注释）或本机 LDraw 库的 `parts/` 目录（只取顶层 .dat 文件）。目录表确定备料单位。缺少的零件应先核对拼写，再把确认可用的零件加入目录。示例目录仅覆盖各自模型。
- `--stock` 读取带表头的 CSV，字段顺序为 `part,color,quantity`。同一零件与颜色可以来自多个料盒，各行非负整数相加。未提供库存的组合按零库存计算。CSV 中的 `to_buy` 为需求减库存并以零为下限，已有余量保留在 `on_hand`。
- `--root "名字.ldr"` 单独为某个子模型备料。颜色 16 沿各层父引用继承。当最上层仍有未指定颜色的零件，按诊断加 `--root-color 4` 等实际颜色。常规数字色及 0x2RRGGBB 直接色均可，边线色 24 不能用作实体件颜色。
- `--trace 文件名` 向 JSON 添加该件在各颜色下的装配路径。默认最多显示 1000 条，可用 `--trace-limit N` 调整。超过上限时，`trace.total_occurrences` 给出精确总量，`trace.shown` 给出已展示数。`assemblies` 单列每种子模型的实例数。几何变换决定空间位置，不改变用量。
- 可见错误返回状态码 2，诊断写入标准错误。未知子模型、目录外零件、递归、无效引用和留空的颜色均中止输出。用 `-o` 将成功报告完整替换到目标文件，发生模型错误时保留上次导出。

## 范围与验收

输入可为自包含 MPD 或单个 LDR，按第一个 FILE 或显式根开始。文件名含空格、大小写差异、斜杠方向以及 !DATA、NOFILE 边界均可处理。目录中的物理件（包括内嵌 Part 或 Shortcut）按一件计算；子件几何不会误作采购条目。STEP 是搭建顺序，忽略几何线、着色和图片。可见的 BUFEXCHG、CLEAR、部分 LPub 备料指令触发错误。外链装配应先打包为 MPD。软件不联网更新零件或把 LDraw 号转换为商店货号。旧式编辑器的其他私有指令可能改变最终搭建状态，适用范围是普通实体模型。

项目编号 20261201-fe49a5ab-P08，负责人 /root/p08。关键难点是按实例传递颜色、区分实体零件与几何，以及用同一份定义的多条装配路径解释库存差。验收以可重开 CSV、实物号对账、重复装配与失败后恢复为准。选择依据和对照见[需求与设计](docs/sources.md)，过程见[迭代记录](ITERATIONS.md)。

## 大批量重复装配

程序先检查可达引用与循环，再按父模型到子模型的顺序，将相同模型与传入颜色的实例数合并。采购数量使用整数，独立于显示多少条路径。追踪时只走能到达所选零件的分支，并在取得指定数量的实例后停止。记录的是 MPD 文件内的装配关系，能备到多少件仍取决于所给目录和库存。

```sh
python3 -B brickbill.py examples/10030-1.mpd --catalog examples/10030-parts.txt --trace 4274.dat --trace-limit 3
python3 -B tests/check_star.py
python3 -B tests/scale.py
```

Roland Dahl 的 Imperial Star Destroyer 含 136 个 FILE 块。主模型展开为 283 个子模型实例、3037 个零件、205 种零件与颜色组合。示例目录由模型中直接引用的外部 DAT 名称整理，用于核对解析结果；它不能证明商店库存或零件版本仍可订购。[逐行导出](evidence/star-destroyer.csv) · [第二种枚举方法的核对结果](evidence/star-check.txt) · [作者与许可](examples/CAreadme.txt)

在同一台 Linux 主机上，35 层二叉重复基准的输入仅 3264 字节，但包含 137,438,953,472 个实体件。V2 触及 250000 次引用上限；V3 一次约 0.036 秒得到精确的三行用量。这个时间含 Python 进程启动；模型的独特颜色和引用拓扑会影响耗时。[改进前](evidence/scale-v2.txt) · [改进后](evidence/scale-v3.txt)
