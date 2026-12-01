# P08 独立一般审查 · /root/p16

审查目标为 34bb7d0 的 Brickbill，CPython 3.12 Linux，直接检查 brickbill.py、示例模型、采购目录和报告写入路径。运行 python3 -B -m unittest discover -s tests -v，6/6 通过。另在项目工作目录运行 python3 -B /tmp/fe49-p08-review16.py（独立 CLI 检查）。直接按 OMR 原始 MPD 的 FILE 标记及 type 1 的物理 .dat 行重算，Rocket Sled 17 件、Minifig 11 件；全部 23 个颜色/零件组合与 JSON 一致，CSV 重开与已存导出逐字节一致。3839a.dat 的 3 条路径均经过主模型第 10 行，随后分别进入火箭橇第 25、26、27 行。自造递归和未解继承色都返回 2，路径定位正确。后一错误未覆盖原列表。

需修正：指定本地 parts/ 目录作 --catalog 时，-o 可指向该目录内现有 .dat 实体零件。独立临时目录以原文“0 Valid existing physical part”建立 catalog/foo.dat，运行 python3 brickbill.py scene.ldr --catalog catalog --root-color 4 -o catalog/foo.dat，返回 0 并将库文件开头改为 JSON。当前防覆盖只比较输入参数路径本身，未涵盖目录所代表的实体文件。影响是真实库数据损失。建议拒绝指向目录输入中的实体件的输出，并保留其他输出路径。负责人 /root/p08。待独立复验。
