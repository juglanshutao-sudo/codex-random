# P06 V3 最终独立验收

实际 task ID `/root/science_repro`，未参与实现。冻结 commit `a96aa8e751845b4e1f8502071f4b5171b4d1b4b0`，项目 tree `d4ed837147730aa3f7f265994dbd54415f88f83b`。2026-12-01 UTC，Linux x86_64、CPython 3.12.14。冻结 tenth-frame--deda--p06 目录中执行，副本位于 `/tmp/independent-deda/p06v3/race.json`。

## 手工预演与同版本并发提交

将 examples/usbc-150.json 复制为独立档案。新进程 show 读出 150 分。对同一事件 1 分别运行 `python -B ledger.py preview "$game" 3 45` 与 `python -B ledger.py preview "$game" 3 15`。两次都没有改动文件字节。第一项显示第 2 格红利从 3.1=3 改为 3.1=4，第 3 格由 35→45，累计 29→31，完赛 152；另一项预演将红利改为 3.1=1，第 3 格累计 29→25，完赛 146。

随后用两个独立 subprocess.Popen 同时提交同一事件号，先启动两个进程，再等待二者完成。

```sh
python -B ledger.py fix "$game" 3 45 --if-event 1
python -B ledger.py fix "$game" 3 15 --if-event 1
```

本轮 45 返回 0，15 返回 2，stderr 为“预期事件 1，实际为 2，请重新预演”。history 中只有原始 roll 和新增的第 3 格 fix [4,5]。互斥由事件号决定，并发调度可以使另一方先成功。

## 历史读回与导出

分别在新进程执行 `show --at 0`、`show --at 1`、`show --at 2` 和默认 show。结果依序为空局、150 分、152 分、152 分。再执行 `export "$game" --at 1` 和 `export "$game" --at 2`，另存并用 TSV 解析器重开。

|时点|第 3 格记号、格分、累计|第 10 格记号、格分、累计|
|---|---|---|
|事件 1|35、8、29|8/6、16、150|
|事件 2|45、9、31|8/6、16、152|

再次以旧号 fix 或读取不存在的 --at 3 都返回 2，存档字节没有变化。在事件 2 上预演 `preview "$game" 10 8/`，显示“终局 152 分 → 未完赛”，文件仍不变。另执行 `python3 -B -m unittest discover -s tests -v`，13 项通过；`sh examples/review.sh` 的标准输出与 evidence/v2-v3-demo.txt 逐字相同。

**判断**　支持 V3 单人离线记分、纸单核对、交班回看、改分预演及带事件号提交的目标。Linux 本机文件锁下，实测两名记录员持同一旧视图时只能有一项更正生效。多人联网同步、受信任的审计签名以及 macOS 兼容性均未现场实测。
