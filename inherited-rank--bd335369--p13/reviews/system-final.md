# P13 独立系统终验

2026-12-03，评审人 `/root/system_audit`。产品版本 V3，批次 `20261202-bd335369`，冻结提交 `0466d197d9367e1cf9f3448a8fadcba36fda568f`。评审人负责独立 V1 与本次终验，未参与产品研发。环境为 Linux、CPython 3.12.14；以下命令从对应项目的隔离导出目录运行。

```sh
review_dir=$(mktemp -d)
git -C /workspace/random-lab archive 0466d197d9367e1cf9f3448a8fadcba36fda568f:inherited-rank--bd335369--p13 | tar -x -C "$review_dir"
cd "$review_dir"
```

**判定：通过。** 上轮的非法指令误收与输入覆盖均已关闭。V3 能按具体请求逐拍解释等待时间，在持锁者交接和更高优先级任务介入时，分段及优先级与手算相符。[V1 反例与操作](system-v1.md)

### 正式入口复验

- 对上轮同一份 `unowned.r` 与把操作名替换成 `dance` 的 `bad.r`，分别运行 `python3 -B oracle.py FILE` 和 `python3 -B rank.py replay FILE`。合法错误记录两处均退出 0；非法脚本两处均退出 1，标出作业 A 的非法指令。输入语言由统一校验器检查，等待图和事件顺序仍由 oracle 独立重算。
- 复制上轮四作业场景后创建硬链接，执行 `python3 -B rank.py compare custom.json --save alias`，退出 1，运行前后输入的 SHA-256 相等。另存新文件 `sys.r` 及重新打开均退出 0。`python3 -B review_probe.py` 另验证直接路径、软链接、目录目标及无效输入时目标文件状态。
- 用 V1 报告中的 L、J、H、X 四作业场景执行 `python3 -B rank.py explain sys.r J R`。两种策略下 J 均在 [1,4) 等待。[1,2) 锁主 L 执行，[2,3) 新锁主 H 执行，[3,4) 链外的 X 以优先级 10 执行。总数均为链内 2、链外 1；开启继承后 L 的优先级从 1 升至 8。相同等待时长下，报告仍正确显示状态差异。要求第二次申请时退出 1，说明实际只有一次；只改存档中 J 的交接时刻，explain 拒绝该记录。
- 执行 `python3 -B v0.py`、`python3 -B verify.py`、`python3 -B verify_explain.py` 和 `python3 -B oracle.py evidence/*.replay.json`，全部通过。覆盖 320 个生成调度共 9,540 帧，以及五份历史归档、递归自锁、开放环和重复申请。Pintos 课例中分锁释放后仍保有未释放锁上的捐赠，与项目对双锁的重算一致。[Pintos 公开测试](https://raw.githubusercontent.com/wookayin/pintos/master/src/tests/threads/priority-donate-multiple2.c)

### 残余范围

结论适用于声明的单核、零时长锁操作和有限输入规模。开放等待只累计到观察截止点。链内、链外是对实际 CPU 归属的划分；真实内核切换开销和多核调度需另外测量。
