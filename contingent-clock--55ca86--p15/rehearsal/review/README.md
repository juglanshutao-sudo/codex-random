# 《不确定时钟》馆藏卡彩排独立复验

**签判：通过。** 在候选提交 `446443e29cd7426c993ef5b731f40455b41ff4c4` 上，切后记拍、提前一至两拍两张约定可以按当拍口令操作；切前恰早一拍、校对可晚至第 3 拍两张约定分别有可核验的反例。本次结论限于两个岗位的离线桌面排练、0 至 4 的整数拍、完整可靠口令及零拍响应。实测对象是 CLI 的判定和分派，现场 OBS、人的反应时间与录像质量均未测量。

## 版本与独立性

原批次 `20261202-55ca865826`，项目 `contingent-clock--55ca86--p15`，续做单 `FDEEP-55CA86-P15-R1`。基线为 `2cb25abb990d5c673b575d37a2c48078cc350a00`，约定冻结于 `59fa455e15cac20d2e01041059e309361ba7e36d`。候选项目树为 `75a2ea3e9f302c0f94713e682af65fc6757b49c6`，排练子树为 `a8a69769efd52f242f142b1b3ec470f4db1a0f0a`。

独立复验员依据书面约定自行写死四组口令和时间窗，从 25 种 Cut/Beat 排程出发计算真值；然后将每个世界选中的排程按可见历史核对。排序和比较不依赖作者求解器、模型、oracle 或测试脚本。在接到候选 SHA 前已固化脚本、预期和计划。候选提交仅整理了冻结说明中的 OBS 链接，四份输入逐字节等同于冻结本。[盲测计划](blind-plan.md) · [独立穷举器](truth.py) · [预期输出](predictions.json)

| 候选前已提交给主审的材料 | SHA-256 |
|---|---|
| truth.py | `a956c737eb45daff1912bd48e85dee1e418b23a389687bf94a8315691612e840` |
| predictions.json | `c76f41aac00a4a806f7b1c348216415df355e30d198af9637d74dcd2e88365a4` |
| blind-plan.md | `58893e54c4a53ebd9a827b4a4b47a608b1127daf14a901ddcf46b0be9de44a15` |

通过 `git ls-tree`、`git cat-file` 导出候选项目的 68 个 blob，逐个重算 Git blob ID，所有待测源文件设为只读。独立测试在新进程中调用正常 CLI；最后另作读者复现。原版 127 个小网络保留其历史记录，本次计数仅含四张提示单。

## 真值与现场操作

| 约定 | 有排程的世界 | 预知未来时，全世界排程的组合数 | 看完当拍再行动的组合数 | 先行动再听当拍口令 |
|---|---:|---:|---:|---:|
| 切后记拍 | 4/4 | 1 | 1 | 0 |
| 恰早一拍 | 4/4 | 1 | 0 | 0 |
| 提前一至两拍 | 4/4 | 16 | 1 | 0 |
| 校对可晚至第 3 拍 | 5/6 | 0 | 0 | 0 |

组合数只计算实际可达历史上的动作表。两份正案均须在 Go 到达当拍 Cut。恰早一拍的输入在第一拍听不到任何口令时，无法区分 (Proof=2, Go=2) 和 (Proof=2, Go=3)。第一拍记号会误第二种，等待会误第一种。宽窗输入则要求两个世界均在第一拍记号。晚校对输入的唯一不可能世界是 (Proof=3, Go=2)。候选逐世界计数和判定与独立预期全部相符。[逐项黑盒结果](summary.json)

- 将两个正案分别从新求出的树导成图，在新进程重开。两种表示都覆盖每案四个世界，对五拍的信号、动作和最终时间逐一比对。双信号输入交换顺序，结果相同。实走六场时只在读完当拍决定后才写下一拍。30 次交互全部在给未来口令前作答，包括空拍划 Beat 和双信号当拍 Cut。漏掉期限内必须到达的 Proof，在第 2 拍报错并停止，未给出 Cut。[36 次 CLI 调用和原始响应](calls.json) · [六场逐拍收发](live.json)
- 两个负例在新进程重新核验均为 VERIFIED。删去一个控制动作分支、将必败世界换成同历史上确有合法续排的世界，均被核验器拒绝。正图去掉同拍双信号分支或删掉该分支的 Cut，全情景回放均拒绝；跨输入装图、装反证也都以退出码 2 拒绝。这验证的是列出的内容、历史和输入绑定，并无密码学身份鉴别试验。[原始命令、退出码与诊断](calls.json)
- 切后例的排程预算 99/100、博弈预算 42/43 分别得到 UNKNOWN/CONTROLLABLE。全回放预算 19/20 分别得到 UNKNOWN（0 条已验证）/VERIFIED（4 条）。两个负例各用预算 1 重开，均为 UNKNOWN；恰早一拍的随包证书在 137/138 得到 UNKNOWN/VERIFIED。上述 UNKNOWN 均正常退出，读者须读状态字段。[CLI 记录](calls.json) · [随包证书边界](reader.json)

## 读者与资料

以项目的 `rehearsal/README.md` 为入口，从 P15 目录执行说明中的命令。打开随包切后策略得到 Proof=1、第二拍空、Go=3，第三拍切、第四拍记；打开宽窗交互，输入两次空行、`Proof,Go`、两次空行，第一拍记、第二拍切。两次输出与随包轨迹逐拍相同。依说明新存的图可复开，随包两图、两反证与独立新合成的文件逐字节相同。最后按说明重跑作者的两项脚本，输出也与随包 JSON 逐字节相同。读者可从行动栏直接决定切换或划记号；两个负例各给出应调整的约定。归档及对外交付应直达排练入口，项目顶层 README 展示原 V3。[读者步骤、原始响应与文件散列](reader.json)

独立打开 OBS 官方指南，核实其描述在左侧编辑、保持右侧直播场景、通过 Transition 切换，以及内置 Cut 和 Fade。两位操作者、口令窗口、静止卡片、拍内先见信号及零拍响应来自该排练约定。资料能支撑场景操作，软件试验能支撑有界策略判定。[OBS Studio Overview Guide，Studio Mode 与 Scene Transitions](https://obsproject.com/kb/obs-studio-overview#studio-mode)

## 复跑

下列命令从本报告所在目录执行。将 repo 设为含上述完整提交的 Git 检出路径。需 Python 3.10+ 和 Git。本次使用 Linux、Python 3.12.14；逐拍管道探针使用 POSIX 的 `select` 及 `/dev/stdin`。临时目录中保留导出、各次命令及收到的答复。原始记录内的绝对路径属于当次复验机。

```sh
repo=/path/to/repository
review_dir=$(mktemp -d)
python3 -B truth.py > "$review_dir/predictions.json"
cmp predictions.json "$review_dir/predictions.json"
python3 -B review_cli.py 446443e29cd7426c993ef5b731f40455b41ff4c4 --repo "$repo" --output "$review_dir/run"
python3 -B live_pipe.py "$review_dir/run"
python3 -B reader.py "$review_dir/run"
```

[黑盒探针](review_cli.py) · [逐拍管道探针](live_pipe.py) · [读者路径探针](reader.py)

签署人：独立复验代理 `r1_independent`，2026-12-04 UTC。签判对象为上述候选提交与项目树。
