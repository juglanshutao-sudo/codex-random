# 半步枝园 · Fairy 工单 FDEEP-427DB095-P14-R1

批次 `20261202-427db095`，P14。基线为 `2cb25abb990d5c673b575d37a2c48078cc350a00`，项目树为 `c2830fc6c11ddbc48c37067460089b5923467bcb`。以下命令均从项目目录执行。首次试玩者可直接打开[三道试题](first-play.md)。

## 一盘叉枝，两种先手

`fork.grove` 是本次复验用的三边盘。默认盘的两根独立茎会分别坠落；这里的蓝梢与红梢共用一条蓝主干。图中标签与终端的 `cut ID` 一致。

```text
blue_tip       red_tip
    \ B bud   / R leaf
          joint
            | B trunk
          ground
```

蓝方开局只有两种选择。剪 `trunk` 会使两条梢一起坠落，红方立即无刀可剪。剪 `bud` 则留下蓝根红梢，值为 1/2，红只能剪 `leaf`，蓝再剪 `trunk` 获胜。红先时也只能剪 `leaf`，余下两条蓝边的值为 2，蓝剪根便结束。按最简数规则，原盘的蓝方选项是 0 和 1/2，红方选项是 2，之间最简单的数为 **1**。因此开局的 `hint` 选局值较高的 `bud`，而 `trunk` 同样能赢。[枚举表与手算](oracle.txt) · [独立枚举程序](enumerate_game.py)

把原盘调到零只需一条独立接地的红边，值为 −1。`balance` 输出的新盘把原主干、蓝梢、红梢依次命名为 `c1e1`、`c1e2`、`c1e3`，补入的红边为 `c2e1`。以下是实际四局的着法，顺序从左到右。[完整终端实录](transcript.txt)

| 棋盘 | 先手 | 实际剪口 | 终局 |
|---|---|---|---|
| 原盘，+1 | 蓝 | `bud` → `leaf` → 跨窗口续剪 `trunk` | 红无着，蓝胜 |
| 原盘，+1 | `reset R` 后红先 | `leaf` → `trunk`，最后蓝梢随根坠落 | 红无着，蓝胜 |
| 调平盘，0 | 蓝 | `c1e1` → `c2e1` | 蓝无着，红胜 |
| 调平盘，0 | `reset R` 后红先 | `c1e3` → `c1e2` → `c2e1` → `c1e1` | 红无着，蓝胜 |

零盘两种蓝开局分别留下 −1 和 −1/2，两种红开局均留下 +1，后手都有必胜应对。独立程序从两种先手出发，按交替回合枚举所有着法。原盘到达 5 个不同盘面，调平盘到达 9 个，合计去重为 10 个。每行还列出从该盘面分别让红、蓝先走的胜者和全部胜负最优着法。逐盘对照生产程序，共核验 28 个盘面与先手组合、27 个合法剪口的前后局值和坠落清单、20 个最佳值提示及 8 个无着回合，均与枚举一致。[逐盘对照记录](check_positions.txt)

## 入门、拒绝非法着与跨窗口续局

旧版 README 有胜负和接地规则，实际开局与 `help` 却只列命令。首次面对这张盘的玩家能见到合法剪口，但要解释为什么剪根后两种颜色会同时坠落，仍需离开游戏查说明。本次在 `play.py` 的开局和 `help` 补上三句规则。独立检查在 128 边直茎和 12 边非直茎上均能开局并请求提示，本轮沿用现有求值器和规模上限。[旧版同盘首屏与帮助](before-help.txt) · [现行同盘实录](transcript.txt)

实录从命令行 `--help` 开始。蓝误剪 `leaf` 得到拒绝，随后 `board` 与开局逐字相同。请求 `hint` 后再核对一次，回合、局面和合法着仍相同。两步合法着后保存；自动重跑会先移走原盘输入，再由两个新进程分别 `replay`、`play` 该存档，逐字比较历史与画面。

两个同时打开的 XFCE 终端还验证了真正的窗口切换。左窗 `/dev/pts/0`（CLI 1474）存盘后保持打开；右窗 `/dev/pts/1`（CLI 1488）从文件恢复。两窗都显示第 2 手、值 1、蓝走、唯一合法着 `cut trunk`。右窗走完后显示第 3 手、红无着、蓝胜。键盘输入由自动化发送。真人首玩记录仍待收集。[读档同屏截图](windows/resume.png) · [续玩终局截图](windows/win.png) · [窗口、进程与文件摘要](windows/session.txt)

## 重跑

直接用游戏复开已交付的两手存档，仅需 Python 3.10+。查看历史用 `replay`，继续下用 `play`，进入后输入 `cut trunk`。

```sh
python -B cli.py replay evidence/fdeep-r1/windows/checkpoint.match
python -B cli.py play evidence/fdeep-r1/windows/checkpoint.match
```

要自行造零盘，在可写的临时目录保存下面的两个输出，再进入 `play`；走完一局可输入 `reset R`。

```sh
scratch=$(mktemp -d)
python -B cli.py make 0 "$scratch/bare.grove"
python -B cli.py balance evidence/fdeep-r1/fork.grove "$scratch/bare.grove" "$scratch/zero.grove"
python -B cli.py play "$scratch/zero.grove"
```

复验脚本在临时目录创建棋盘与存档。独立枚举和原测试使用 Python 标准库；驱动真实 PTY 的脚本需要 POSIX 与 `pexpect`。本次记录使用 Python 3.12.14、pexpect 4.9.0、78 列终端。其他 Python 版本可能调整 `argparse --help` 的排版。

```sh
r=evidence/fdeep-r1
scratch=$(mktemp -d)
python -B "$r/terminal_run.py" > "$scratch/transcript.txt" && diff -u "$r/transcript.txt" "$scratch/transcript.txt"
python -B "$r/enumerate_game.py" > "$scratch/oracle.txt" && diff -u "$r/oracle.txt" "$scratch/oracle.txt"
python -B "$r/check_positions.py"
python -B verify.py
python -B verify_puzzle.py
python -B probe_v0.py > "$scratch/v0.csv" && diff -u evidence/v0.csv "$scratch/v0.csv"
```

## 与已有依据的对照

- MIT SP.268 的接地剪枝、分量相加与零盘后手胜，分别由同次双梢坠落、`balance` 证书、两种先手的实局及全部后继核对。
- Bartlett 的最简数规则给出叉枝值 +1；《Winning Ways》的单茎规则给出蓝根红梢 +1/2 与独立红茎 −1。[项目原有参照及页码](../../references.md)
- 原有 `verify.py` 的 5 项检查与 `verify_puzzle.py` 的 4 项均通过，覆盖短茎、共享支撑、环、存档、造题等。V0 的 255 个串逐字节匹配归档。此次新增的叉枝及双窗口证据位于本工单目录。
