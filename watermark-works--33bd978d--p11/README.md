# 迟到事件工坊 · Watermark Works

给流式系统学习者的单分区事件时间实验台。通过一个可编辑的 JSONL 闸机日志观察同一窗口按水位首次出数、补数订正和超期旁路，保存断点后可在新进程中继续。只需 Python 3.10+ 标准库。

在本项目目录执行：

```sh
python3 -B works.py examples/turnstiles.jsonl
python3 -B oracle.py examples/turnstiles.jsonl
d=$(mktemp -d)
python3 -B works.py examples/turnstiles.jsonl --through 4 --save "$d/state.json" > "$d/first"
python3 -B works.py examples/turnstiles.jsonl --resume "$d/state.json" > "$d/rest"
cat "$d/first" "$d/rest" | cmp - evidence/v0-oracle.jsonl
```

日志每行一条操作。可复制样例后追加事件或水位，使用 `--width 10 --grace 5` 配置一轮新实验。窗口按 0 对齐，左闭右开，时间和值为整数。水位只前进或停留。对窗口末端 E，水位到达 E 时输出当前累计值，随后每条获准补数立即更新。水位到达 E+grace 后该窗退出，后续输入原值进入带 `kind=late` 的逻辑旁路。相同水位不会重复发射。跨越多个边界时按起点、键的 Unicode 顺序发射已建窗口。文件结束不会推进水位。

输出中的 `at` 是触发输入行号，`revision` 从 1 开始。以 `(key,start)` 为键覆盖旧记录，同窗多条 pane 的 total 不能相加。首次在容忍区内出现的键立即发出 `phase=late_update,revision=1`。样例 east 在第 4 行给出 7，第 5 行订正为 9，第 8 行的负调整订正为 8，第 10 行则因水位等于截止值 15 被旁路。第 12 行跨越两个边界，仍会输出 west 的累计值 7。输入和值为原创教学样本。
