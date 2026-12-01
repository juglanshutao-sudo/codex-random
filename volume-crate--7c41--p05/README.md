# Volume Crate · 分卷移交

把一个文件夹分装到容量相同的离线介质，每个文件完整留在一卷。接收方可带着原目录清单单独验一卷，也可集齐各卷后一次还原文件内容、文件名和空目录。

## 五分钟走一遍

在 Linux 上使用 Python 3.10+ 和支持 `renameat2(RENAME_NOREPLACE)` 的本地文件系统。仅用标准库。先运行 `python3 example.py` 看一套会实际创建文件、分卷、混入错件再回装的示例。下面的命令可用于自己的目录。

```sh
python3 crate.py plan incoming catalog.json --capacity 4700000000 --reserve 4194304 --unit 4096
python3 crate.py pack catalog.json incoming shipment
python3 crate.py verify catalog.json shipment/VOL-0001 --volume 1
python3 crate.py verify catalog.json shipment
python3 crate.py restore catalog.json shipment recovered
```

1. 在源目录外生成清单。容量和保留量均为十进制字节；每个文件的计入成本为向上取到分配单元的字节数，空文件成本为零。为卷标、目录、索引和目标文件系统开销设置足够保留空间。工具不会探测光盘、格式化磁盘或写入设备。
2. `pack` 对完整源树重新盘点并比对清单，为每一卷生成 `label.json` 和 `objects/`。音频或压缩包等大文件不会被切碎。源文件大于单卷可用空间时会列明文件名并拒绝出单。
3. 将每个 `VOL-xxxx` 文件夹整体复制到一张盘。保留独立、可信的原 `catalog.json`。检查单张介质时，目录参数可直接指向介质上含 `label.json` 的文件夹。程序逐文件核验字节数与 SHA-256，同时检查卷号、目录外来件和缺件。
4. 恢复时把各卷及清单复制成与 `shipment` 相同的目录结构，在新的输出路径执行 `restore`。成功退出码为 0，验证或文件错误返回 2。损坏或错误的卷不会发布部分还原目录；用原卷或其他完好副本替换损坏件后重试。

### 输入和保真边界

选用静止、可读、可信的源树；需要在持续写入的文件系统上采集时先做文件系统快照。快照时间、权限、ACL、时间戳、扩展属性、硬链接关系及稀疏布局不在格式内。符号链接与设备节点会被明确拒绝。文件名须能跨介质移交，路径组件经过相对路径、保留字符、设备名称及规范化大小写冲突检查。卷内对象按稳定序号命名，保留原路径的对应关系在清单内。`catalog.json` 和输出目录必须使用新路径。每次核验都以调用者提供的清单为基准；若需要防范清单与载荷同时被替换，请单独保存经认证的清单。

### 价值与参照

目标用户是向容量受限介质交件的档案整理人员。fpart 文档描述按体积/数量切分文件树的工作流，BagIt 工具文档展示接收端重新校验文件包。这里推断把可复查的卷分配与独立回装放进同一流程能减少手工对照；尚无用户采用率数据。开发期间实际读取的三个上游能力如下。

- fpart 的分区规则支持文件数量、大小和扫描输入。本项目关注同容量介质、校验与还原，未实现 fpart 的实时流式扫描。[fpart README](https://github.com/martymac/fpart/blob/master/README.md)
- bagit-python 的 `--validate` 工作流启发接收端独立重验。Volume Crate 使用本项目格式，不能与 BagIt 跨工具互读。[BagIt README](https://github.com/LibraryOfCongress/bagit-python/blob/master/README.rst)
- OR-Tools 示例对物品唯一归属、容量和使用箱数建模。这里的局部求解与下界证据可从清单独立复核，普通使用无需安装求解器。[OR-Tools bin packing](https://github.com/google/or-tools/blob/main/ortools/linear_solver/samples/bin_packing_mip.py)

未采用上游实现或再分发上游内容。代码由本批 P05 编写。Python 标准库、Linux 本地目录和 GitHub 文档读取用于开发与核查。批次 `20261201-7c41e938`，负责人 `/root/p05`。

## 验证与演进

- V0 验证容量模型。6, 5, 3, 2, 2, 2 字节的完整文件在 10 字节容量下可用两卷装完（6+2+2、5+3+2），首次适应降序法会占三卷。该反例是优化阶段的验收夹具。
- V1 实现从盘点到回装的真实 CLI；逐字节比较原目录与还原结果，损坏后验证退出码及输出目录均符合约定。见 [实际运行记录](evidence/v1.txt)。
