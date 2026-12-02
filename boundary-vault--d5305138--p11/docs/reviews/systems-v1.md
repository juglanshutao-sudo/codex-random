# P11 独立系统评审 · systems-v1

## 结论与版本绑定

**Verdict: `changes_required`。** 完整 CLI、实际逐字节恢复、内容寻址去重、损坏定位、并发锁、进程中断和 C++ 分块均通过本次检查；发现一个需要修正的完整性检查缺口：文件叶路径超过格式上限时，verify 给出成功，而同一快照 restore 拒绝。问题不能作为正常限制放过。

Reviewer：`/root/review_systems`；角色 `ordinary`；`implementation_participation=false`。评审未参与生产实现，未改生产代码、作者证据或 Git。所有新材料仅在本项目 `docs/reviews/systems-v1*`。

| 版本字段 | 精确值 |
| --- | --- |
| reviewed_commit | `1477b35cd0c3319b8ad5aa85ffd20f9439a65a70` |
| reviewed_tree | `f94c0854f060c6ccb32aaba664030cc62a6c011d` |
| reviewed_source_sha256 | `ea9ef2b7065c3b70c2c6ab4d3283812baddda38dcbcc052d6f9426019c4c32ab` |
| reviewed_remote_commit | `ddd10428c8d7a42657bc450044866d9b9a3cea34` |

初始核对 51 个来源文件，工作区字节与冻结清单逐项一致。根代理提供远端版本标识后，本评审又通过 `source_manifest.py` 独立重算该提交，tree/source_sha256 与原冻结完全相同，见 [source-binding.json](systems-v1-evidence/source-binding.json) 和 [remote-source-binding.json](systems-v1-evidence/remote-source-binding.json)。远端发布状态由根代理确认；本报告没有替代 push 验证。

## 盲读视觉观察与阅读范围

先实际打开 `evidence/demo/boundaries.png` 和 `comparison.png`，之后才读 README、设计与 `visual-decisions.md`。第一张图能分清固定分块、Gear、FastCDC 在前插 137 字节后的旧块复用；坐标有 KiB 单位，注明 SHA-256 决定块身份。第二张图区分原始重复字节与含压缩/元数据的存储比例，注明小型原创样本与每条件一次，未用图形掩盖适用范围。无可见裁切或重叠，原始观察见 [blind-visual-notes.txt](systems-v1-evidence/blind-visual-notes.txt)。它们是实际程序图，未声称浏览器验收。

阅读 README、format、design/reference/visual说明，以及 C++ chunker、Python chunker/repository/fs/snapshots/restore/format/CLI、oracle 和三组测试。为遵守“不写生产目录”，将 29 个已哈希核对的构建/测试来源复制到本评审临时目录，编译与既有测试在那里运行；副本清单保存在 `copied-files.json`。测试结束后清理副本、安装产物、重复输入/恢复目录，保留脚本、日志、摘要及问题最小仓库。

## 实际验证

独立流程脚本：`python -B docs/reviews/systems-v1-evidence/reproduce_review.py`。脚本只接受与冻结清单相符的来源字节，重新建立临时副本，并把每条 CLI 的实际参数、cwd、退出码及完整输出留在 [commands.json](systems-v1-evidence/commands.json) 和同目录日志。共 40 条已记录命令；另有两次真实流式 RSS 测量。全部流程断言通过，开放问题由另一个 probe 明确记录。

| 真实操作 | 结果与含义 | 证据 |
| --- | --- | --- |
| C++20 build + help | 0；构建出的 native 是流程实际使用的可执行文件 | `build.*`、`help.*` |
| init → snapshot → list → inspect → verify → restore | 原创输入含 2 MiB 确定性二进制、UTF-8 名称、空目录、零字节文件和 mode/纳秒 mtime；恢复逐文件哈希、长度、权限、mtime一致 | `original-tree.json`、`snapshot-first.*`、`restore-first.*` |
| 同内容再次快照 | `new_objects=0`、`new_object_bytes=0`，内容寻址实际去重 | `snapshot-identical.stdout.txt` |
| 前插内容并修改另一个文件 → diff → latest restore | 报告内容变化、旧块复用 >0；新版逐字节恢复一致 | `diff.stdout.txt`、`restore-latest.*` |
| 已存在恢复目标、源 symlink、仓库/源嵌套 | 都拒绝；已有恢复目录保持不变 | `existing-target.*`、`source-link.*`、`nested-source.*` |
| 外部持有 flock → snapshot → 释放锁重开 | 忙返回 5，释放后 list 正常 | `concurrent-lock.*`、`released-lock.*` |
| 实际 `_exit(86)` 于 tree_published | 新 snapshot 未出现；既有 snapshot 继续 verify 并逐字节恢复 | `crash-tree-published.*`、`post-crash-*` |
| 翻转对象 payload 字节 | verify 返回 3，定位至 α-data.bin / 对象 ID；restore 不发布目标，清理本次 staging | `corrupt-verify.*`、`corrupt-restore.*` |
| 离线从源码安装，再换 cwd 使用安装命令 | help/init/snapshot/verify/restore 全部 0，恢复字节一致；native 随安装包可用 | `offline-install.*`、`installed-*.stdout.txt` |
| 既有测试 | 18 tests / 7.745s / OK，含全部六个真实发布中断点、源改写、路径伪造、独立原有 oracle | `unit-tests.log` |

表中路径均相对于 `systems-v1-evidence/`。既有测试是 `PYTHONDONTWRITEBYTECODE=1 make -C docs/reviews/systems-v1-evidence/frozen-copy test`，不是复述作者测试报告。

### 独立分块不变量与流式验证

本评审另写独立数学 oracle，不导入生产 Python/C++ 或作者 oracle：按格式定义重算 Gear 表，对每个候选位置用至多 64 个系数的加权多项式求模，按声明的 cut-before-trigger 规则取边界。以独立 seed 的 17,009 字节输入，min/avg/max=64/256/1024，覆盖 FastCDC normalization 0/1/3、Gear、fixed，分别以 1 与 4093 字节缓冲读取。**10 组边界长度及累计偏移均与 oracle 完全一致**。这补充了作者默认参数 oracle 的广度，见 `independent-oracle.json` 和 `oracle-*.stdout.txt`。

另让 native 实际流过 8 MiB 与 128 MiB 零字节文件，分别输出 128 与 2048 个 64 KiB 块，最后偏移均正确；单独测量子进程的 max RSS 为 8576 / 8448 KiB，见 `stream-8388608.json` 与 `stream-134217728.json`。这是本机两次内容流式观测，支持源码中 max+read_buffer 的保留内容上界；它不证明整个 Python 目录元数据内存恒定，也不是普遍吞吐基准。

## Finding P11-SYS-001 — Important / open

**位置：** `boundary_vault/snapshots.py` 的 `verify.visit`，特别是 230–241 行：对当前目录 `path` 做 4096-byte 检查，但计算每项 `full` 后仅在目录递归时继续校验，文件叶节点漏检。

**独立输入：** 用普通 JSON/hashlib 构造合法 canonical 树和 snapshot，全部摘要、计数、mode、empty-file SHA正确。16 个目录组件各 255 UTF-8 字节，最深目录路径 4095 字节，加 `/x` 后文件路径 **4097 字节**；深度 16，远低于 128。未使用生产 validator 帮它“合法化”。这只伪造清单，不创建真实超长 OS 路径。

**实际行为：** `verify repo SNAPSHOT` 返回 0、`ok:true`、`verified_files:1`、`issues:[]`；同一 ID 的 `restore --into target` 返回 3、`snapshot path exceeds 4096 bytes`，目标不存在。完整命令、输出和仓库保存于 [path-length-probe.json](systems-v1-evidence/path-length-probe.json)、`path-length-probe/repo/`。

**预期/影响：** 格式有效性应与恢复前检查一致。verify 不应把按自己的格式不可恢复的快照认定为通过。这是“完整性成功”的误报；恢复安全保护生效，没有证明任何越界写入。问题不是加密/认证威胁模型的要求，也不依赖攻击者绕过 SHA-256；对合法哈希但非法路径格式的验证本就是交付范围。

**修正建议：** 每个 entry 的完整相对路径按 UTF-8 **字节数**检查，包含文件叶；与 `load_tree` 共用约束或提供一致性回归。覆盖 4096/4097-byte 文件路径、目录路径、多字节 Unicode、已存在目标不变。不要仅放宽文档或取消 restore 校验。

**Owner：** `/root/p11`。**待复验：** open，需作者修正后对新固定提交独立复跑上述触发输入与边界对照。probe 脚本 `path_length_probe.py --code PROJECT --output NEW_JSON` 可重建同类仓库并保留另一个输出；它当前故意断言本版已观察到的失败模式，修正版本应使该旧模式断言失败并输出拒绝证据。不会覆盖最初的问题记录。

## V3、对照差距与限制

本次真实 tree_published 中断后，旧快照仍可恢复，但仓库可能留有无引用对象/树或隐藏临时文件。以实际中断仓库为基础，增加排他锁下的可达性检查与审慎清理，是有证据支持的 V3 深化；任何删除都须先计算所有已发布 roots 的可达集合，拒绝损坏引用链并保护活对象。该建议独立于必须先修正的 P11-SYS-001。

代码确实是流式 C++ Gear/两阶段掩码分块，存储按明文 SHA-256 复核，文件 fsync → 无覆盖硬链接 → 目录 fsync，最后发布 snapshot；恢复私有 staging 后 Linux renameat2 no-replace 发布。平台仅本次 Linux/Python3.12/g++14.2，未验证网络文件系统、恶意同用户并发篡改、Windows或物理断电。未加密、未认证；不把这些测试扩张为安全备份结论。现有图表只有小样本单次比较，未复现论文数据或运行 Restic/Borg，也没有必要据此要求生产备份工具全功能。
