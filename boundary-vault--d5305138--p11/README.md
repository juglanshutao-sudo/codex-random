# Boundary Vault · 内容边界快照

把普通文件目录保存成不可变内容寻址快照，查看文件增删与块复用，并逐块、逐文件
验证后恢复到一个新目录。C++20 FastCDC 分块器负责读取字节；Python CLI 负责目录树、
SHA-256、压缩、持久化与受控恢复。数据存储**未加密、未认证**，这是本地快照与机制
检查工具，不能称为安全备份系统。

**当前版本：1.1.0；V2 路径修正与 V3 `recover` 已实现，等待独立复验。**
V1 独立评审发现 `verify` 漏查文件完整路径的 4096 字节限制，原结论和失败证据
保留在 [systems-v1.md](docs/reviews/systems-v1.md)。修正后的作者回归不能代替独立通过。运行证据见
[evidence](evidence/)，设计与实际阅读的三项主参照见 [docs/design.md](docs/design.md)
和 [docs/references.md](docs/references.md)。没有浏览器界面或浏览器验收声明。

## 安装与第一条完整流程

需要 Linux、Python 3.10+、g++（支持 C++20）。运行期仅 Python 标准库与本项目的
原生可执行文件；本次实际验证环境是 Python 3.12.16 与 g++ 14.2.0。

```bash
python3 -m boundary_vault build
python3 -m boundary_vault init /path/to/new-repository
python3 -m boundary_vault snapshot /path/to/new-repository /path/to/source --label first
python3 -m boundary_vault list /path/to/new-repository
python3 -m boundary_vault verify /path/to/new-repository --all
python3 -m boundary_vault restore /path/to/new-repository latest --into /path/to/new-restored-directory
```

仓库和恢复目标必须是**尚不存在**的目录，父目录必须已存在；源目录、仓库和恢复
目标不相互嵌套。`snapshot` 输出完整快照 ID。可在后续命令使用至少 8 位唯一前缀，
或 `latest`。成功结果为 JSON；一般错误 JSON 写入 stderr。`verify` 和 `recover`
的完整性报告写入 stdout，即使其中 `ok` 为 false；脚本应同时检查退出码。

编辑源文件后再次 `snapshot`，用两次返回的 ID 比较：

```bash
python3 -m boundary_vault diff /path/to/new-repository OLD_ID NEW_ID
python3 -m boundary_vault inspect /path/to/new-repository NEW_ID --path measurements.csv
```

`diff` 分别报告增加、删除、类型变化、内容变化和 mode/mtime 变化；也计算新快照中
沿用旧快照块的字节数。`inspect` 给出有序块长度与摘要，累加长度即可得到边界。
`snapshot` 区分新对象物理字节、对应原始字节、复用引用字节、树和快照元数据字节。
不变的内容再次快照不会增加数据对象，快照记录本身仍然新增。

安装为独立命令需要已安装 setuptools 和 wheel（离线构建避免自动下载）：

```bash
python3 -m pip install --no-build-isolation --no-deps .
boundary-vault --help
```

源码构建时编译 C++；平台 wheel 已包含原生分块器。平台 wheel 仅针对构建平台，
其他 Linux 架构应从源码构建。不会自动下载编译器。

## 能力、原理和取舍

FastCDC 采用 Gear 滚动哈希、最小块前跳过、目标尺寸前后不同掩码与最大截断。
默认 min/target/max 为 2/8/64 KiB，归一化级别 2；块身份与整文件身份均用 SHA-256，
不把 Gear 哈希当内容身份。Gear 表、掩码和边界约定具有明确格式版本；不兼容
Restic、Borg 或其他 FastCDC 实现的仓库/边界输出。

```bash
python3 -m boundary_vault init repo-fixed --mode fixed
python3 -m boundary_vault init repo-gear --mode gear
python3 -m boundary_vault init repo-custom --min 1024 --avg 4096 --max 32768 --normalization 1
```

三种分块策略使用相同的 SHA-256、zlib level 6（仅压缩后更小时采用）与元数据格式。
可选目标是 256 至 1,048,576 的二次幂；最小值至少 64，最大值至多 16 MiB；满足
min ≤ target ≤ max。`gear` 保留同样的最小跳过与最大截断，只关闭归一化。
固定分块在目标长度切块，作为相同格式的实际对照。

快照发布顺序是数据块→目录树→快照。每个不可变文件先临时写入并 fsync，再原子
硬链接到最终名称并 fsync 所在目录；最终名称不会覆盖已有文件。重复对象先完整
校验再复用。一个目录对应一棵树，空目录与零字节文件均保留。仓库使用内核 flock；
进程退出会释放锁，冲突操作明确返回 busy。

恢复前验证完整路径树；逐块解压并检查摘要，在写入时再次计算整文件摘要。所有内容
在私有同级临时目录准备好并 fsync 后，使用 Linux `renameat2(RENAME_NOREPLACE)`
发布目标。已有文件、目录或符号链接均不会被覆盖；普通失败会移除本次临时目录。
文件系统必须支持这些本地 POSIX 操作；没有验证网络文件系统或物理断电恢复。

## 中断后的残留检查与清理

进程中断可能留下未被任何已发布快照引用的块、目录树或临时文件。1.1.0 新增
`recover`，默认只检查并输出 JSON 计划：

```bash
boundary-vault recover /path/to/repository
boundary-vault recover /path/to/repository --apply --expect-plan PLAN_TOKEN
```

第二条命令中的 `PLAN_TOKEN` 替换为首条结果里的 `plan_token`。`--apply` 才会删除；
`--expect-plan` 可选，用于要求仓库仍与已查看的计划完全一致。如果状态改变，命令
返回 2，重新检查后再使用新计划。省略 token 时仍会在排他锁下重新检查当前状态。

报告包括已发布快照、可达树和块的 ID、逐文件验证结果、每项候选的路径与摘要，
以及阻止清理的具体原因。清理前会验证全部已发布快照的完整图、计数、路径、块和
整文件摘要。候选只能是已验证且无引用的对象/树，或严格命名、大小受限的普通
`.tmp-<32 位小写十六进制>` 文件。已发布快照不会删除，空的对象分片目录会保留。
损坏的已发布图、损坏的孤立对象、未知条目、符号链接和特殊文件都会阻止清理；
这些内容保留供检查，不能凭猜测当作垃圾。

dry-run 持共享锁，apply 持排他锁。执行前重新扫描整个命名空间并比较计划；每次
删除前复核父目录、文件身份与内容，随后 fsync 所在目录。检测到替换会停止。
清理中断可能只删除了部分无引用项；再次运行会从剩余状态重新规划。成功清理后
再执行应删除 0 项。这里只承诺遵守 flock 的正常写入者之间的并发行为；无法防御
同用户恶意进程在最后一次检查和 POSIX unlink 之间强行修改路径。

`candidate_file_bytes` / `unlinked_file_bytes` 是删除名称对应的文件长度总计。
`estimated_reclaimable_file_bytes` 按 inode 和硬链接数估算：临时名称若仍与一个
保留对象共用 inode，删除该名称不算释放整个文件。估算不等于磁盘空闲空间变化，
不含目录、inode、日志或其他文件系统开销。该版本为清理重复扫描和哈希全部仓库，
大型仓库的时间成本明显；未采用索引或免校验快速路径。详细契约见
[docs/recovery-design.md](docs/recovery-design.md)。

## 文件范围与路径规则

- 仅普通文件与目录。源目录、父路径或树内的符号链接、FIFO、socket、设备等
  明确拒收，不静默跳过。仓库内链接也不会被跟随。
- 支持 UTF-8 名称与空格。组件不能包含 `/`、`\`、`:`、NUL、无效 Unicode，
  不能为 `.` 或 `..`。组件 UTF-8 最多 255 字节，快照相对路径最多 4096 字节，
  目录深度最多 128。所有清单路径都会再次验证，不能写出恢复目标。
- 保存普通权限位 `mode & 0777` 与纳秒 mtime。**不保存**所有者、ACL、xattr、
  setuid/setgid、硬链接身份或稀疏分配；硬链接恢复为两个内容相同的普通文件，
  稀疏文件按逻辑零字节读取和恢复。
- 读取前后检查 inode/设备/类型/大小/mtime/ctime，并在发布前做一次完整元数据
  清点。普通并发改写会中止发布；这不是跨文件的瞬时文件系统快照。请先暂停正在
  写入的应用。恶意同用户并发修改源或仓库不在此实现的防护保证内。
- SHA-256 能定位偶然损坏；仓库没有密钥、加密或消息认证，不能防止攻击者重写
  整个哈希引用链。对象不可变是本工具的写入纪律，不是存储设备的防篡改能力。

## 复现与证据

```bash
make test
python3 scripts/failure_probes.py --out evidence/replayed/failure-probes.json
python3 scripts/demo.py --out evidence/replayed/demo
python3 scripts/plot_results.py --input evidence/replayed/demo --out evidence/replayed/demo
python3 scripts/recovery_probes.py --out evidence/replayed/recovery-probes.json
python3 scripts/package_check.py --out evidence/replayed/package-check.json
```

测试包含独立多项式 oracle、冻结 known-answer、五种缓冲、空/短/周期/零串、
真实 CLI 重新打开、磁盘损坏、伪造路径、源改写、锁冲突和六个发布中断点。
`BOUNDARY_VAULT_FAULT=chunk_temp_fsync|chunk_published|tree_temp_fsync|tree_published|snapshot_temp_fsync|snapshot_published`
是专门的故障探针：在指定位置真实调用 `_exit(86)`。只在临时实验仓库使用。
清理另有 `recover_before_delete`、`recover_after_unlink`、`recover_after_fsync`
三个真实退出点。V3 证据保留在 [evidence/v3](evidence/v3/)，包括所有保留快照的
重新打开、逐字节恢复、dry-run 未改变数据、清理再执行的幂等性和隔离安装结果。
这些探针证明指定进程中断点的行为，不声称模拟了硬件缓存和物理断电。

比较使用 [examples/protocol.json](examples/protocol.json) 的原创确定性输入历史：
原始数据前插/删除、增量 CSV、PNG 与 ZIP 重写。它记录块数、净写字节、元数据、
压缩与实际 CPU/墙钟时间，并恢复每个版本进行独立字节核对。数据集很小、每条件
一次运行、测量包含本机文件系统成本；不据此声称普遍优于成熟备份工具。
图是由实际数据生成的静态图，不是浏览器截图。绘图额外需要 Matplotlib；核心
CLI、测试和数值报告不需要它。

退出码：0 成功；2 参数/范围问题；3 完整性校验失败；4 文件系统错误；5 仓库忙；
6 源目录发生变化；86 注入中断；130 用户中断。`verify` 遇损坏仍输出结构化报告，
包括快照、路径、块序号、偏移、摘要和错误；恢复不会发布不完整目标。

## 仍有差距

这是透明、可重现的基础系统项目。尚无远程后端、加密、增量文件缓存、打包索引、
保留策略或自动回收；`recover --apply` 是显式残留清理，不做快照保留策略。
块逐个 fsync 会限制小块写入吞吐量。流式文件内容内存有界，目录树/块引用元数据
仍随数量增长；单棵目录树序列化上限 32 MiB。`recover` 不重建丢失快照、不修复
损坏内容，也不清理仓库外的初始化或恢复暂存目录；无法验证的残留需要人工诊断。

来源、许可证、实际版本与迭代记录分别见 [docs/references.md](docs/references.md)、
[LICENSE](LICENSE)、[docs/iterations.md](docs/iterations.md) 与
[docs/owner-report.md](docs/owner-report.md)。独立评审单独记录在
[docs/reviews/README.md](docs/reviews/README.md)，作者不会自签独立通过。
