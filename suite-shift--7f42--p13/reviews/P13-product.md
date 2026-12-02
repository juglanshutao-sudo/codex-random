# P13 · SuiteShift 独立产品实测

**修订版通过。** 单包迁移、成对修复和第三方复核可用。初审发现的双输出恢复、压缩输入及非法版本问题均已以原反例复验关闭。

独立任务 `/root/review_systems/P13-product`。受审 Git 修订为 `209e129e1c904568c5494d29c41f55460249126b`。该快照来自发布负责人，在私有副本 `/tmp/system-review-p13` 运行。Linux x86_64、Python 3.12.14、dpkg 1.22.22、Dose 7.0.0。外部 `/tmp/7f42-dose/usr/bin/dose-debcheck` 的 SHA-256 为 `4462ad0e76b0b3e265bd490c843ee8e4fd4d42752a1dfb1b49d97994274c9067`。

## 实际工作流与外部重算

在项目目录执行以下命令，变量 `A` 和 `B` 分别代表两个发行版的真实索引摘录。

```sh
A=examples/real/bookworm.Packages
B=examples/real/trixie.Packages
python3 suite_shift.py compare "$A" "$B" liblzma-dev --batch liblzma5 liblzma-dev -o review.json
python3 suite_shift.py replay "$A" "$B" liblzma-dev --apply liblzma5 --export review.Packages -o review-replay.json
/tmp/7f42-dose/usr/bin/dose-debcheck --deb-native-arch=amd64 --deb-ignore-essential --checkonly=liblzma-dev:amd64 --explain -f review.Packages
python3 -B -m unittest discover -s tests -v
python3 tools/experiment.py /tmp/system-review-p13-results --dose /tmp/7f42-dose/usr/bin/dose-debcheck
```

- 重开 JSON 得到 4 个组合，迁移前见证含 liblzma-dev、liblzma5、gcc-12-base、libgcc-s1、libc6。各单包迁移均失败，两个极小原因各有唯一向前修复，恢复掩码均为 3。两个库共同升级到 5.8.1-1+deb13u2 可安装。在单换运行库的导出上，Dose 返回 1，并指明旧开发包缺少 `liblzma5:amd64 (= 5.4.1-1+deb12u1)`。SuiteShift 的对应命令成功计算后均返回 0。
- 10/10 单元测试通过。程序的三组实验重算得到穷举 800 项，359 项可装；迁移 64 个子集，最小掩码 3 和 4；Dose 512 个混合仓、4096 个存在的目标，1984 可装、2112 不可装，零分歧。检查实验代码可见 Dose 读取原始输入的拼接，独立于产品的归一化导出。单架构、确实存在的目标和默认 Essential 设置是这组外部数字的适用边界。
- 分别运行 `python3 tools/excerpt.py bookworm /tmp/7f42-bookworm-Packages.xz` 和 trixie 对应命令。输出分别与发行样本 `cmp` 一致，摘录 SHA-256 分别为 `ea7d603cae11e1f81129da2ea12c81526ff0e0904e215124ca687521866876c2` 和 `bdcda1ebaa3f6b7cbc28e2c16b7ca6de9fbcbc6a0735dbf806be08f4e486b005`。工具在读取完整压缩输入时核验了记录的散列。
- 独立附加对照运行 `python3 /tmp/system-review-p13/own_dose.py`。128 个确定性仓（种子 2026120100–2026120227），每仓七个包，使用 amd64/all、四种含 epoch/波浪号的版本、带/不带版本的虚拟提供，以及可能出现的 Pre-Depends/Depends 替代和 Breaks/Conflicts。逐目标核对原始生成文本和 Dose 的 `-s -f`，显式切换隐式 Essential。共 1792 项、零分歧。忽略 Essential 时 726/896 可装，包含时 545/896 可装。此项不覆盖多架构或安装脚本。
- 阅读 `debmodel.py` 搜索分支、模型和见证验证，以及 `suite_shift.py` 子集枚举、极小修复和写入次序。非单调失败样例需要考虑全部真子集；从小到大的遍历保留已找到的极小反例，符合该项要求。[Debian Policy 包关系](https://www.debian.org/doc/debian-policy/ch-relationships.html) · [Debian Policy 版本](https://www.debian.org/doc/debian-policy/ch-controlfields.html#version) · [Dose 手册](https://manpages.debian.org/trixie/dose-distcheck/dose-debcheck.1.en.html)

## 可复现问题

1. **高，失败的 replay 会更换先前的导出。** 在测试目录先放入含 `prior export` 的 `prior.Packages`，运行 `python3 suite_shift.py replay "$A" "$B" liblzma-dev --apply liblzma5 --export prior.Packages -o "$A"`。退出 2，输入获得保护，但旧导出被替换为本次的 1830 字节。交班文件可能与上次成功的 JSON 错配。应先检查两个目标与两份输入及彼此的别名、可写位置，并在公布前准备输出。用旧结果的字节摘要复测错误路径与失败后的重试。
2. **中，不是 XZ 内容的 .xz 文件产生 traceback。** `printf bad > corrupt.xz` 后执行 `python3 suite_shift.py compare corrupt.xz "$B" liblzma-dev`，实际退出 1，末尾是 `_lzma.LZMAError`。README 为输入错误约定退出 2。应将坏归档异常转成带文件名的输入诊断，并覆盖无效文件头、截断文件与正常压缩。
3. **中，不完整的 Debian 版本被接受为有效。** 仅含 `Package: ab`、`Version: 1:`、`Architecture: amd64` 三行的 Packages，作为 compare 的两端并查询 ab，退出 0 且给出安装见证。`dpkg --validate-version '1:'` 退出 2，说明冒号后缺少版本。类似地 `1:foo` 得到本地 0、dpkg 1。校验应先拆 epoch，再对剩下的上游版本要求非空且以数字开头。合法的 `1:1:2` 在两方均通过，应作正向回归对照。

结果仅支持所列静态共安装输入与条件。没有测量全镜像吞吐率，也没有端到端进行系统安装。

## 修订版独立复验

修订 `d534252be46b793f641710004166b2904e2cd1f8`，从新的私有副本 `/tmp/system-review-p13-final` 重做。产品单测 14/14；同一 Dose 的 4096 项、穷举 800 项、64 个迁移状态以及复核人生成的 1792 项与初审结果一致。独立故障脚本 `python3 /tmp/system-review-p13-final/own_failures.py` 涵盖以下各项。

1. 在已有导出与 JSON 上尝试输入别名、两个输出同名、符号链接、硬链接、父目录缺失及目标为目录，七次均退出 2，四个已存在文件的 SHA-256 保持不变。在实际文件上单独注入第二次 rename 的 OSError，第一次输出原先存在时恢复旧内容，原先不存在时清除半成品，旧 JSON 保留；改回有效路径后 replay 返回 0，重开 JSON 再用 Dose 验证导出为 broken（参考退出 1）。本项验证常规发布异常下的回滚，未模拟系统断电或对同一对输出的并发写者。
2. 坏头和截断两种条件分别应用在 gzip、XZ，四次均返回 2，诊断明确包含出错路径，无 traceback。相同的真实索引压成合法 .xz 和 .gz 后都得到预期迁移回归。
3. 对 `1:`、`1:foo`、`1::1`、`2147483648:1` 均拒绝；对 `1:1:2`、`2147483647:1` 和 `1:2~beta-1` 均接受。七项与本机 dpkg --validate-version 的有效/无效判定一致。初审的一项高、两项中问题均关闭。
