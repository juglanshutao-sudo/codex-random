# Tar Pax Map · 归档块图

在归档审计中，同一个条目的“起始块”可能指局部扩展头，也可能指成员头。这个只读命令行工具给出两者及载荷的位置。输入一个字节地址，还能查到该字节所在的 PAX 属性记录、属性的实际值，以及哪些成员采用了这次声明。

## 用随附样本定位一次覆盖

使用 Python 3.10+ 标准库，在此目录运行。样本是同一批保育记录的合成 TAR，包含两个同名成员，成员序号按归档顺序从零计。

```sh
python tar_map.py examples/intake.tar
python tar_map.py examples/intake.tar --block 2 --block 4
python tar_map.py examples/intake.tar --byte 520 --byte 1540 --byte 1560
python tar_map.py examples/intake.tar --json > intake-map.json
python tar_map.py examples/intake.tar --byte 520 --json
python -B -m unittest -v
```

字节 520 落在全局 `comment` 记录中，成员 1、2 沿用该值。字节 1540 落在局部 `comment` 中，成员 0 采用修订值。字节 1560 落在同一扩展的另一条记录，决定成员 0 的长路径。局部扩展起于块 2，成员头在块 4，成员数据占 [2560, 2568)，随后的填充占 [2568, 3072)。[实际输出](evidence/record-query.txt)

## 阅读完整映射

* `members` 保存逻辑成员、有序编号、原始路径、成员头地址、载荷的地址及长度。每个有效属性含值、来源类型及源字节地址。PAX 字段的来源地址指记录的首字节，USTAR 原始字段则指字段起始处。遇到 USTAR 路径前缀时另列前缀的地址。
* `extensions` 保存全局和单次 PAX、GNU 长路径和链接目标。每次声明均保留。遇到重复关键字，以最后有效的来源地址匹配成员，值相同的两次声明仍能区分。
* `segments` 从零到文件尾连续覆盖全部字节，使用左闭右开范围，区分头、扩展内容、载荷、对齐填充、双零结束标记和尾部零块。按字节或 512 字节块查询使用二分查找。查询全局属性时遍历成员以计算实际受影响的编号。
* 普通文件内容通过 seek 跳过，归档成员不会写入文件系统。工具核验头校验和、长度与结束标记。它不为文件内容提供真实性、摘要或磁盘损伤诊断。解析错误写 stderr，退出码 2。示例可用 `python examples/make_sample.py /tmp/new-intake.tar` 重建，目标须尚不存在。

## 格式与代价

支持未压缩的可定位文件，覆盖 V7 基础头、USTAR、常规 GNU 与 PAX。数值支持八进制和 GNU base-256，保留原始字节无法解码的路径（JSON 中使用代理转义）。PAX 记录按字节长度读取，允许值中的换行和等号，记录删除值用 JSON null 表示。对普通成员，用生效的局部 PAX size 决定下一物理位置。符号链接的目标可直接检查。归档审计保留原始路径文本，无需跟随其中的链接。

单段扩展上限 8 MiB。稀疏文件、未知类型、全局 path/linkpath/size、PAX 与 GNU 对相同字段的混合覆盖，以及尾零之后的拼接归档均会报错。单个全零末块亦会报错。输入内含的普通载荷和对齐区不作逐字节校验。完整 JSON 与成员、分段及每个成员的有效属性总数成正比，特别大的全局属性集合会增加内存占用。重复查询可以在同一命令中给多次 `--byte` 或多次 `--block`。

## 复核与渊源

归档样本、脚本、测试及证据均为本项目生成。V0 用 GNU tar 1.35 与 CPython 3.12.14 在同一条目观察到了两种不同的定位，需求来自 GNU tar 的块号查阅工作流。设计还查阅了 libarchive 解析器和 POSIX.1-2024。具体依据及比较边界见[调研与验收约定](research.md)。

独立实测 KiCad 9.0.2+dfsg-1 自带的真实图像归档，全部 4,936 个逻辑成员的名称、载荷起点和大小与 Python tarfile 的结果一致。可用 `python -B examples/check_installed.py /path/to/images.tar.gz` 重做；该脚本仅在临时文件中解压外层 gzip 并检查 TAR 索引，终端输出含未压缩归档摘要。KiCad 数据不随项目提供。[原始数据核对结果](evidence/kicad.txt) · [复跑摘要](evidence/installed-replay.txt)

[阶段与修正](evidence/stages.md) · [独立评审](reviews/p04.md) · [验证输出](evidence/v3-tests.txt)
