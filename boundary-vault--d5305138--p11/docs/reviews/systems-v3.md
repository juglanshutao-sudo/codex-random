# P11 独立系统最终复验 · systems-v3

## 结论、身份与证据恢复

**Verdict: pass。P11-SYS-001（Important）已独立复验关闭；无新增开放 finding。** 本次是第二次文件系统丢失后新执行的复验，当前报告引用的新命令、日志、输入与结果均实际存在。

Reviewer `/root/review_systems`；role `ordinary`；implementation_participation=false。没有修改生产、作者证据、历史 systems-v1 或 Git；新写入仅限本项目 systems-v3*。

前一轮 V3 复验确已完成，但其新文件未及时保存到远端而丢失。本文不复造那批 raw 日志，不沿用其命令/测试计数。远端保存的原 V1 报告和证据仍完整保留；本次重新建立关键 V3 和旧触发器证据。最初的恢复检查点标记 unable_to_verify，现在已被本次实际结果取代。

| 固定字段 | 精确值 |
| --- | --- |
| reviewed_commit / reviewed_remote_commit | `a5fb2bfd4ba7f92733f80edd2d6a9c3dd68c746c` |
| reviewed_tree | `a6b3a82fc5bddd09e94135a4484ec456de39b126` |
| reviewed_source_sha256 | `05d4fa15246998846917de8431d31f6d2223954e10b789334015f3a7dd6f34b1` |
| 完整项目树等价的此前远端版本 | `3d52f04c32a92bd41324b67fe8599c7467603468` |

本评审使用批次 source_manifest.py 独立重算上述两个不可变提交，完整 tree 和 canonical source hash 相同；77 个来源文件逐项与工作区字节一致。见 [source-binding.json](systems-v3-evidence/source-binding.json)。不绑定浮动 HEAD，也不代替根代理的远端发布验收。

## 原 Important finding 的真实重跑

原 [systems-v1.md](systems-v1.md) 中 P11-SYS-001 的旧失败记录保持不变。原 path_length_probe.py 字节一致复制到新证据目录，源/复制 SHA-256 均为 `0d8194b130957ae14fc9a70cd432b1403eef65016b36b3711e1c5785d87e45f3`。本轮实际运行 argv、退出和完整输出见 [original-probe-run.json](systems-v3-evidence/original-probe-run.json)、[original-path-probe.json](systems-v3-evidence/original-path-probe.json)。

同一类有效 canonical/hash/count 的清单中，16 个 255 字节目录组件加 `/x` 仍产生 4097 字节文件路径。现在 verify exit **3 / ok:false**，报告 kind=path、entry_type=file、超过 4096 字节；restore 也 exit **3**，目标不存在。原脚本最后断言旧缺陷行为 verify==0，故脚本 exit **1** 是旧断言不再成立，不是修正失败。

另独立使用普通 JSON/hashlib 生成多字节 UTF-8 名称的 4096/4097 字节叶路径，不导入产品 validator 来计算预期。4096 字节 verify/restore 均成功，逐级 dirfd 打开确认真实空文件；4097 字节二者拒绝且目标未发布。见 [path-byte-boundaries.json](systems-v3-evidence/path-byte-boundaries.json)。共享 full-path 检查现在覆盖文件叶，没有只放宽文档或取消恢复保护。

Finding：P11-SYS-001 / Important / **closed**；owner `/root/p11`；recheck_pending=false。历史影响是“完整性成功”误报，本次已消除；未证明任何越界写入。

## 本轮实际执行与独立不变量

复现：`python -B docs/reviews/systems-v3-evidence/recheck.py`，退出 0。**40 条实际命令、35 条独立断言全部通过**。完整 argv/cwd/退出码/stdout/stderr 在 [commands.json](systems-v3-evidence/commands.json)，断言在 [assertions.json](systems-v3-evidence/assertions.json)，脚本与控制台记录均保留。以下只统计本次恢复后的新执行。

| 操作/独立输入 | 实际结果 |
| --- | --- |
| build、2 个已发布快照、第三次 snapshot_temp_fsync 真 `_exit(86)` | 两个 roots 保留；第三次留下对象/树/临时 snapshot 而没有新 root。 |
| 自写 raw JSON 活图遍历 | 从 snapshot/tree 原始 JSON 递归收集 live tree/object IDs，不调用产品图遍历；与 recovery plan 完全相同，所有候选在独立保护路径集合之外。 |
| 默认 recover dry-run、live object 的临时硬链接 | 全仓库名字/类型/字节摘要前后相同；别名可以清理，但未错误计为回收仍有保留链接的 inode 字节。 |
| token 缺少 apply、看完计划后增加残留 | 前者 exit 2；后者旧 token apply exit 2 且零删除。 |
| 未知目录、指向外部 sentinel 的严格命名临时 symlink | apply exit 3，全部仓库内容与 sentinel 保持原样。 |
| 真实 plan/apply 间新 root 发布 | write-locked API 实际 put_snapshot，未 mock 检查；旧 plan 停止且零删除，fresh plan 保护 3 个 roots；清理后 3 个版本均精确恢复。 |
| live object payload 翻转 1 bit | apply exit 3，未删除无关 orphan 或 temp；损坏活图阻止整体清理。 |
| 另一个进程持有 flock | apply busy exit 5，零删除；释放后可继续。 |
| recover_after_unlink 真 `_exit(86)` | 恰好少 1 个候选，live 图字节摘要完全不变；重新打开 verify 并逐文件 bytes 恢复两个已发布版本。 |
| fresh token apply、再次 apply | 剩余候选清理完成，再执行 removed=0；再次验证/逐字节恢复成功，空目录/零文件存在。 |
| 离线安装 1.1.0，换 cwd 使用安装命令 | 安装、dry-run、apply、verify 全部成功；实际 import 路径来自隔离安装目录。 |

输入是独立 seed 112323 的 33,017 / 34,041 / 39,031 字节二进制、UTF-8 文本、空目录和零文件。restore oracle 直接比较文件集合与每个 bytes，不以产品 ok 或内容 hash 报告作为真值。保护图前后在 `protected-before.json`/`protected-after.json`；新 root 竞态在 `new-root-plan-race.json`。构建/安装完整副本在成功后已清理，复现脚本按冻结清单重建。

另本轮实际执行针对恢复与路径的 unittest：`python -B -m unittest test_recovery test_paths -v`，**13 tests / 22.290s / OK**，完整输出在 commands.json 的 targeted-recovery-path-tests。它们使用 hash 核对后的临时源副本并覆盖发布残留、替换、错误路径等；未为复制遗失计数重复全部旧分块测试。

## 阅读、可视产物与实现边界

本评审此前已完整阅读 C++ chunker、Python CLI/format/repository/fs/snapshots/restore 及 V3 recovery；当前不可变完整项目树与当时远端相同。本次重新核对 brief/REVIEW、源码绑定、原触发器、实际 CLI 和恢复 API。原 V1 已保存的独立分块 oracle、buffer 不变量、流式 RSS 与完整 CLI 证据仍可查，不把它们算作本轮新执行。

本轮实际重新打开 boundaries.png 与 comparison.png：前插字节后的旧块复用、KiB 单位、SHA-256 身份与小样本限制仍清晰，无可见裁切。最初 V1 的盲读顺序与记录仍在旧报告中；本轮熟悉产物后的再检查不冒称首次盲读。V3 的新交互是实际 JSON CLI，mode/can_apply/completed/token/candidates/blockers 能区分检查与执行；无浏览器验收声明。

代码先在共享/排他 flock 下扫描 namespace 并核验全部已发布图，候选仅为严格命名/大小有界的普通 temp 或已验证的不可达 object/tree，从不删除已发布 snapshot。apply 再扫描绑定计划，复核 anchors/候选 inode 与内容，逐项 unlink+fsync，最终复验活图。回收可中断重规划，不冒称整个删除序列原子。

实际平台为本轮 runtime.json 的 Linux/Python 环境。已观察常规锁竞争和可检测 namespace 变化；不把这扩大为防御同 UID 恶意进程在最终检查与 POSIX unlink 间强改路径。网络文件系统、物理断电、Windows 未验证。未知目录/损坏 orphan 保留诊断，仓库外 staging 不属 recover；多次全仓库哈希扫描没有大型吞吐承诺。存储未加密/未认证，仍不是安全备份产品。上述是明示范围，不用于放过任何已发现核心功能错误。
