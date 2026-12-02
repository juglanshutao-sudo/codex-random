# 迭代与实验记录

## V0 · 旋转下标与空表

2026-12-02。先在 `solver.py` 实现双向删边。核心风险是把暴露环的尾部当成环，或边删边读导致第 i 人次选的末选错一位。先在完整旧表上收集所有接收方的劣后无向边，再统一删除。

用 `PYTHONDONTWRITEBYTECODE=1 python3 experiment.py` 对照 `oracle.py`。独立基线枚举每一种完美配对，逐人列出排在现搭档前的位置，用双向愿望检查稳定性；不导入求解器或复核器。对每个有解输入，具体返回值须在基线全部稳定解中。四人每个成员有 6 种排序，所有 1,296 个输入都测试三种分组，其中 216 个触发旋转，150 个有多解，48 个无解。六人 200 份排序每份枚举 15 个分组，八人 80 份每份枚举 105 个分组。三组均零差异。保留固定种子、计数和 [原始报告](evidence/oracle.json)。结果支持保留此索引约定；较大样本不构成普遍正确性的数学证明。

## V1 · CLI 与独立证书复核

2026-12-02。在 V0 基础上增加 `roomrotor.py` 的三个命令、完整严格偏好与分组校验、开放的 JSON 证书格式。复核器保留原始邻接集合，自行验证每个提议的被拒人以及每次旋转的后继关系、待删边集和终止条件。候选配对检查输出每个阻塞对双方的两个可比较名次。

`examples/two-rotations.json` 与 `examples/no-solution.json` 分别由 `oracle.random_profile(8, 0)`、`oracle.random_profile(8, 36)` 产生，均经历两个旋转。第二份末次删去 0–5、0–7、5–7 三条边，三人同时空表。运行 `python3 roomrotor.py verify examples/no-solution.json evidence/no-solution.certificate.json` 得到 `verified=true, steps_checked=12`。运行 `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -v`，9 项测试全过，其中包括上述 1,576 份排序的证书复核、拒绝篡改、五个阻塞对演示、标准输入和坏输入退出码。环境为 CPython 3.12.14、Linux、标准库。

当前无解验证面向熟悉两阶段算法的读者。对小组提供不依赖 Irving 规则的、逐个配对列反例的解释，将使空表更容易人工交叉复核。大组的运行时限与实际使用延迟还未做基准。

## V2 · UTF-8 管道兼容

2026-12-02。独立评审在 V1 提交 `500d0487aa0b85ee4d1c4724e49aa9f6b5d9c5ef` 重现中文编号经非 UTF-8 标准流失败。V1 通过文本流读写，标准流编码受 `PYTHONIOENCODING` 影响。现在从输入字节显式解码 UTF-8，JSON 输出按 UTF-8 编码成字节。文件读取保持显式 UTF-8。增加真实子进程字节测试，覆盖 ASCII / CP1252，文件 / stdin 两条来源共四种组合，检查输出可以解码为 UTF-8 且配对仍为松–竹。

```sh
PYTHONIOENCODING=ascii python3 roomrotor.py solve examples/two-members.json
PYTHONIOENCODING=cp1252 python3 roomrotor.py solve - < examples/two-members.json
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_roomrotor.CommandTests.test_machine_pipes_are_utf8 -v
```

两个命令均返回 0，输出字节相同。新回归测试通过。

## V3 · 对每一种完美配对给出可查反例

2026-12-02。在 V1 的规约轨迹之外增加小规模逐项证书。每个不稳定分组附一对阻塞者，每个稳定分组明确标记并在核验时再检查所有成员组合。复核器借助双阶乘恒等式核对覆盖数量和分组唯一性，并直接比较原始名次。它没有调用生成器的枚举函数或 Irving 函数。不同顺序的同一分组仍算重复；篡改阻塞者、冒称稳定、遗漏一组和伪造计数均拒绝。

`PYTHONDONTWRITEBYTECODE=1 python3 compare_proofs.py` 对相同输入并行比较两种证明格式的语义覆盖和紧凑 UTF-8 体积；指标不含磁盘缩进。原始结果见 [proof-comparison.json](evidence/proof-comparison.json)。八人无解种子 36 的 12 步规约为 858 字节，新清单在全部 105 种分组上给出反例并通过独立复核，占 7,652 字节。八人有解种子 0 发现两个稳定分组，V1 只需给出其中一个。十人种子 42 独立复核了 945 种分组，其中一个稳定。十二人将有 10,395 份，此模式公开限定为十人；普通轨迹求解仍可用于更大组。

`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -v` 共通过 14 项测试。新测试覆盖四人全体输入的 3,888 项分组、十人上界、十二人拒绝路径、篡改单项或覆盖数和 CLI 往返。用 `python3 roomrotor.py verify-census examples/no-solution.json evidence/no-solution.census.json` 复核随附演示，结果为 105 组、0 个稳定解。

## V3 复验补正 · 中文帮助输出

2026-12-02。评审在 V3 固定提交 `5b6526fe4031c8d761fff9cfbc9808d2123a3868` 确认五个 JSON 命令可在 ASCII / CP1252 环境使用，但 `PYTHONIOENCODING=cp1252 python3 roomrotor.py solve --help` 仍因 argparse 编码中文抛出 UnicodeEncodeError（退出 1）。在解析命令前显式配置标准输出和标准错误的 UTF-8 文本编码，帮助和正常 JSON 共用此输出路径，诊断保留中文文件名。保留前一版固定回执与证据。

`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -v` 全部 15 项通过。新增测试在两种编码下分别启动顶层及五个子命令的帮助，12 次均返回 0、标准错误为空且 UTF-8 中文内容完整；另有两次中文缺失文件诊断均返回 2、UTF-8 路径完整。原有四组中文 JSON 输入输出回归也通过。
