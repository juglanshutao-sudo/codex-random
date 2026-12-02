# Ar Shelf · 静态库成员架

当两个目标文件都叫 `entry.o`，文件名不能唯一标识链接器实际收到的字节。Ar Shelf 给普通 Unix 静态库的每条物理记录编号。你可以核对偏移、逐次出现的 SHA-256，再把所有普通成员导出到一个新目录。需要 Python 3.10+，运行工具本身只用标准库。

```sh
python ar_shelf.py list libexample.a
python ar_shelf.py list libexample.a --hash --json > inventory.json
python ar_shelf.py extract libexample.a exported
```

`exported/manifest.json` 将物理序号、同名出现次序、确切的原始名称字节（hex）、文件内容偏移、大小、SHA-256 与输出路径联系起来。输出文件取名自物理编号，例如 `member-000003.bin`。即使归档中包含绝对路径、上级目录或非 UTF-8 名称，也只会按编号在新目录内写文件。目标目录必须尚未存在；同名重跑不会覆盖前次导出。物理序号从 1 开始，包括名称表与符号表；特殊记录可检查，不会当作目标文件导出。终端显示转义名称，以 manifest 的 name_hex 区分非 UTF-8 字节与字面反斜线。

## 试一次真正的同名库

```sh
python demo.py my-demo
python ar_shelf.py list my-demo/demo.a --hash
python -B -m unittest -v
```

演示需要 GNU ar、C 编译器和一个尚不存在的目录。它分别编译定义不同函数的同名目标文件，再与含空格的长名成员打包，逐个核对原始字节，并用 GNU `ar xN` 分别提取两次做独立对照。省略演示路径会使用临时目录。不同编译器生成的目标文件长度和摘要可能不同。[实际演示记录](evidence/v1-gnu.txt) · [边界测试](evidence/v1-tests.txt)

## 需求与对标

- GNU ar 的 t、x、N 允许查看、提取及指定同名实例。已经实际用 GNU Binutils 2.44 交叉校验。`list` 把实例顺序、偏移和身份放在同一行，批量提取后仍可追溯。[GNU 手册](https://sourceware.org/binutils/docs/binutils/ar-cmdline.html)
- LLVM 的 llvm-ar 提供多种归档格式、O 偏移和 N 实例选择。对照文档设计了普通 GNU 长名与 BSD 内嵌名的偏移测试；BSD 边界目前由按格式构造的样本覆盖。[LLVM 文档](https://www.llvm.org/docs/CommandGuide/llvm-ar.html)
- Go 的 pack 文档说明追加操作可以留下同名成员，说明真实构建工具会产生这种输入。一次导出降低反复指定出现次序的操作成本，这是基于工作流的判断，尚无用户用时数据。[Go pack](https://go.dev/src/cmd/pack/doc.go)

## 实现与边界

逐个检查全局签名、60 字节头、十进制长度、奇数字节成员后的 LF、GNU 名称表项的起始位置、BSD 内嵌名长度。保留普通成员的物理偏移；哈希及内容复制以 1 MiB 为块，清单内存随成员数增加。GNU 名称表上限 64 MiB，BSD 单个内嵌名称上限 1 MiB。只读普通自包含归档。thin 引用外部文件，直接报错；AIX big archive、COFF 特有名称表及其他未声明方言没有兼容性承诺。不解析符号表内部，也不执行目标代码；输入文件应在扫描/导出期间保持稳定。

V0 的关键风险是两个同名成员是否真的在不同位置，以及奇数填充是否改变第二个偏移。两段内容显示在 68、134 两个偏移，且摘要不同。[V0 原始字节](evidence/v0.txt)

V1 加入正式解析、清单、内容流式校验和无碰撞导出，使用真实编译目标和合成损坏/危险名边界。项目负责人为批次 20261201-62de97 的 P08。V1 冻结版已交独立评审。工具、演示、测试与合成数据均为本项目原创；编译器与 GNU ar 作为系统演示依赖。

## 精确提取和交付复查

V2 根据 P08-1 的实操意见加入单项提取。上面的 GNU 实例可用以下任一标识定位第二个 `entry.o`。物理索引计入特殊记录；按名字选择时必须显式指定出现次序。原始名字非 UTF-8 时使用十六进制字节。只创建一个全新输出文件，选不中、选到特殊记录或已有同名目标时返回 2。

```sh
python ar_shelf.py pick my-demo/demo.a second.o --name entry.o --occurrence 2
python ar_shelf.py pick my-demo/demo.a numbered.o --index 4
python ar_shelf.py pick my-demo/demo.a raw-name.o --name-hex 656e7472792e6f --occurrence 2
```

V3 加入从原归档重新核对整套导出的命令。使用示例创建的完整导出目录运行：

```sh
python ar_shelf.py verify my-demo/demo.a my-demo/out
```

核验会重新解析给定归档，逐项比较清单中的物理位置、名称字节、出现次序、内容长度和原始内容摘要，再按物理编号打开导出文件逐块重算 SHA-256。清单记录或文件被替换、缺失、额外文件存在时返回 2；成功时输出普通成员数和总记录数。校验覆盖清单描述的物理结构及导出的所有普通内容；符号表载荷内部、归档头的时间戳及用户身份字段不在比较范围内。校验期间请保持输入归档和导出目录稳定。

GNU ar 2.44 实测第二个同名目标为第 4 条物理记录，其 1,104 个字节与 GNU 单独提取的第二个实例相同。完整目录通过（3 个普通成员、5 条记录），随后仅改变第 4 个成员的一个字节，核验准确指出第 4 个成员并返回 2。[实测记录](evidence/pick-verify.txt) · [7 项测试](evidence/tests-v3.txt)

## 最终验收

V3 代码版本 `ceaeb2d3ed05` 已完成独立复验。从同名 entry.o 中定位第二个实例，与 GNU ar xN 字节一致；复检可定位单字节更改。 [初审、修正与复验记录](reviews/README.md) · [项目元数据](project.json)
