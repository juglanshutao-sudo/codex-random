# SuiteShift

给 Debian 发行维护者的离线命令行工具。提供两份二进制 Packages、一个具体包名和拟迁移的二进制包名，得到迁移前可复核的共安装见证、迁移后状态，以及所有能单独触发回归的子集极小组合。可以导出某个混合仓库的等价关系索引交给 Dose 复核。Python 3.10+ 标准库即可运行，验证环境为 Linux x86-64、Python 3.12.14。

## 试用真实的库迁移

在本项目目录运行：

```sh
python3 suite_shift.py compare examples/real/bookworm.Packages examples/real/trixie.Packages liblzma-dev --batch liblzma5 -o /tmp/suite-report.json
cat /tmp/suite-report.json
python3 suite_shift.py replay examples/real/bookworm.Packages examples/real/trixie.Packages liblzma-dev --apply liblzma5 --export /tmp/suite-replay.Packages
dose-debcheck --deb-native-arch=amd64 --deb-ignore-essential --checkonly=liblzma-dev:amd64 --explain -f /tmp/suite-replay.Packages
```

Bookworm 的开发包精确依赖 `liblzma5 (= 5.4.1-1+deb12u1)`。迁移前见证含开发包、运行库、libc6、libgcc-s1、gcc-12-base。仅换入 Trixie 的运行库 5.8.1-1+deb13u2 后这个版本消失，Dose 返回 `status: broken`（退出码 1）。将两个库同时列入 `--batch liblzma5 liblzma-dev` 即可看到两包共同迁移恢复安装，两种单包迁移都失败。这是使用真实元数据构造的反事实迁移，不能推出该发行版曾经损坏。[原始报告](evidence/library-transition.json) · [Dose 独立输出](evidence/dose-replay.txt)

## 用自己的索引

- `compare BEFORE AFTER TARGET [--batch NAME ...]`。先从 BEFORE 开始，选中的二进制名字整个替换为 AFTER 对应记录，也可新增或移除。批次之外的名字始终来自 BEFORE。省略批次时选取所有建模字段有差异的二进制名字。每批最多 12 个，最多 4096 种迁移。较大批次会明确报错，可指定要调查的名字。
- `replay BEFORE AFTER TARGET --apply NAME ... [--export Packages] [-o REPORT]`。省略迁移集合即可查询基线。导出只保留求解所需关系，用于独立求解。它没有软件包文件或下载所需元数据。
- 输入为 UTF-8 的 Packages，可带 .gz 或 .xz。默认 `--arch amd64`，接受该架构和 all。同名只允许一条记录，包括 Architecture: all 和 native 的重名。TARGET 必须在两份输入之一以真实包名出现。两端都找不到的名字按输入错误处理。
- 两个命令默认忽略 Essential 的隐式依赖，与 Dose 的 `--deb-ignore-essential` 对齐。用 `--include-essential` 可要求共安装所有出现的 Essential: yes 包。二进制仓库摘录难以代表完整基础系统，请据实际仓库解释。同时写 Packages 和 JSON 时先校验两个目标并准备两份内容，再分别原子替换。普通发布错误会恢复已替换的文件；两个路径之间的系统崩溃可能留下不同批次的产物。命令成功计算即退出 0（包括算出 broken），输入错误退出 2。JSON 默认写 stdout。
- 报告含两份输入文件的 SHA256。掩码从 0 开始，第 i 位对应 `batch[i]`，`subsets` 按掩码排序。每个子集都实际求解。状态分为 regression、installable、initially-broken、repaired。基线已经损坏时没有回归原因，基线可装且全批可装时仍可看到中途失败组合。`reason_samples` 记录最多 20 个不同的死路原因；完整失败可用所列迁移名 replay 再交 Dose 求解。

## 从失败找到一起迁移的包

```sh
python3 suite_shift.py compare examples/real/bookworm.Packages examples/real/trixie.Packages liblzma-dev --batch liblzma5 liblzma-dev -o /tmp/suite-pair.json
```

查看 `minimal_failures` 中 `apply: ["liblzma5"]` 的条目。其 `baseline_witness_issues` 会具体列出旧开发包需要的等号关系、原本匹配的版本和混合仓中实际提供的 5.8.1-1+deb13u2。工具用同一批次内的全部状态寻找仅向前迁移的修复。这里的 `minimal_forward_repairs` 指名额外迁移 liblzma-dev，`restored_mask = 3` 对应两个包都已迁移的成功状态。列表为空表示提名批次内没有可用的向前修复，缩回原迁移仍可能恢复安装。修复同样验证全部真子集。见证问题只解释旧计划失效；替代计划是否存在以完整搜索结果为准。[真实成对迁移报告](evidence/paired-libraries.json)

## 模型和取舍

把 Depends、Pre-Depends 的每个逗号分组当作必须满足的子句，竖线提供替代。选中包可以用自己的名字/版本满足关系，或通过 Provides 满足虚拟名。带版本要求的依赖只采用提供版本的候选。Conflicts 和 Breaks 禁止同时选中匹配的其他包，允许一个包声明与自己提供的虚拟名冲突。支持五种 Debian 版本关系、数字 epoch、上游/修订段及波浪号。包自身依赖和依赖环按共安装集合求解。DFS 分支选择候选最少的未满足子句，剪掉发生冲突的分支并对已访问集合去重。成功见证另行逐项核对。

这是单架构二进制包的静态共安装问题。安装顺序、Pre-Depends 环的配置过程、文件覆盖、Maintainer Scripts、推荐依赖、源包组迁移、Britney 的 autopkgtest/年龄/策略不在模型内。Multi-Arch 字段不影响此模型的本地无修饰关系；遇到 `:any`、`:native`、架构限制或 build profile 等未实现的关系语法会报具体包名。多版本列表须先按目标策略投影。工具没有完整 Debian archive 求解器的吞吐量保证，解析完整索引也可能因范围外字段失败。

## 验证及复现

```sh
python3 -m unittest discover -s tests -v
python3 tools/experiment.py /tmp/suite-trials --dose dose-debcheck
python3 suite_shift.py compare examples/lab/before.Packages examples/lab/after.Packages workbench
```

可证伪假设：在声明的语义下，搜索结果和见证与全安装集合穷举一致；适用真实摘录的每个查询与 Dose 一致；所报每个回归集合的全部真子集均可安装。任何一项判断分歧或无效见证都会使实验失败。条件和基线：

| 对照 | 自变量与隔离 | 本次结果 |
| --- | --- | --- |
| 直接枚举所有安装集合 | 40 个固定种子、8–12 包、每个目标，两种 Essential 策略。独立位集判定，含无版本/带版本虚拟提供、替代、冲突 | 800 次，359 可装，判断和见证全一致 |
| 手工逻辑真值表 | 6 个变化的全部 64 个中间仓库。双提供者替换与可修复的三个开关互相独立 | 两种极小原因：sw-a 单独、两个 engine 同时。三开关全换失败，三个单删邻居都可装，仍含更小原因 |
| Dose 7.0.0 | 两份各 8 条真实记录，按原始记录独立拼仓。9 个可变名字的全部 512 个混合仓，分别查询每个仍存在的包，忽略隐式 Essential | 4096 个目标判断，1984 可装，2112 不可装，全部一致 |

原始目标级 CSV、每步搜索状态数、软件版本、耗时与 Linux 进程峰值见 [实测汇总](evidence/summary.json)、[生成输入试验](evidence/generated.csv)、[迁移矩阵](evidence/lattice.csv)、[Dose 对照](evidence/dose.csv)。结论仅在所述试验范围内获得支持；真实样本为依赖闭合的小型库簇，不能估计全档案命中率或大规模运行时间。

## 参照、来源与职责

- Britney 处理真实 testing 迁移，考虑版本更新时包能否一起迁移。SuiteShift 把一个小批次的每个中间状态外显，缺少 Britney 的策略输入与源包调度。[迁移过程](https://release.debian.org/doc/britney/short-intro-to-migrations.html)
- Dose 可给出单个仓库的失败链和成功安装集合。这里以其独立实现核对结果，并增加跨快照的极小变化集。Dose 对架构和工业规模仓库的处理更广。[dose-debcheck 手册](https://manpages.debian.org/trixie/dose-distcheck/dose-debcheck.1.en.html)
- Debian Policy 确定替代关系、负关系、虚拟包及版本顺序。实现只覆盖这里声明的二进制关系。发布工程仍需考虑依赖配置与解包过程。[包关系](https://www.debian.org/doc/debian-policy/ch-relationships.html) · [版本号](https://www.debian.org/doc/debian-policy/ch-controlfields.html#version)

源码和合成夹具使用 [MIT 许可证](LICENSE)。真实样本是 Debian 索引事实字段的摘录，保留上游版本、Source（存在时）、二进制归档路径和哈希。源文件和复现摘录步骤见 [来源记录](examples/real/SOURCES.md)。独立角色检查与批次发布由批次负责人维护；本目录负责人为 20261201-7f42d6a9/P13/lead。工具链为 Python、dpkg、dose-debcheck；产品为 CLI。阶段记录见 [研发记录](evidence/STAGES.md)。

[独立审查、发现的问题与复验](reviews/README.md)
