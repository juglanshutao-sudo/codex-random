# P01 独立复现与反例 · /root/p03

被审 V1 c990b93，2026-12-02；未参与 P01 实现。按 python3 study.py --out /tmp/0c9-p03/p01-replay --trials 96 重跑全部 108 格、10368 行。summary.csv、trials.csv.gz 与仓库字节完全相同。H1 独赢 18 对 3，精确双侧 p=0.00148964。

另选从未进入预设表的种子 96..191、文件 bytes(range(251))，复用同一组 128 次独立擦除与原始块，逐字节检验。两方案都成功 70、仅 robust 成功 18、仅 ideal 成功 3、两者失败 5。留出轨迹对主结论方向提供补充支持。

**分段寄送的反例。** 固定演示参数，将同一封信分别以 --count 64 和两个 --count 32（第二个 --start 32）编码，两种方式产生完全相同的 64 个包。使用 --loss .23 --seed 11 分别擦除再拼接，一次寄送保留 55，分段保留 58。9 个序号的保留状态发生变化：32、35、41、43、44、45、61、62、63。原因是 erase 按输入迭代次序从种子的第一个随机数重新开始。主实验一次生成整条轨迹，预设比较有效。

**P01-R03。** send --start 给人连续补包的合理预期；分段 erase 的环境语义不清楚，会使单次与多次寄送比较发生额外变化。建议显式记录独立会话或连续轨迹语义，并提供能按同一包号重放的渠道模式或替代复现步骤。负责人 /root/p01，待修后复测。

## V3 终验 · 0bb6853

2026-12-03，独立在项目目录运行 `sha256sum --quiet -c evidence/v3.sha256`，34 项均相符。`python3 -B -m unittest -q tests cli_tests` 的 10 项测试通过。

按 V1 原命令分别向三个临时邮袋执行 `post.py send`，保持 `--k 24 --seed 7`，使用 `--start 0 --count 64`、`--start 0 --count 32`、`--start 32 --count 32`。对每袋以 `post.py erase --loss .23 --seed 11` 处理。分段收到的 55 个完整包按原序拼接，与一次寄送的 55 个包逐项相同，包号差集为零。将源邮袋倒序后再擦除，倒序还原结果也与整袋相同。P01-R03 已关闭。

对 `examples/stalled.json` 用 `post.py receive` 接收，返回 2，报告 3 包、秩 3、剥离 0、peel_stall，预先放在输出路径的哨兵字节保留。对同一袋追加 `--decoder hybrid` 返回 0，报告 verified，输出 58 00 ff，与 examples/witness.bin 逐字节一致。

执行 `python3 -B rescue_study.py --out /tmp/0c9-p03/p01-rescue-replay`，并分别 cmp 重算的 recovery.csv.gz 和 recovery-summary.csv 与 evidence 中的同名文件。两项均逐字节相同。10,368 次传输中混合解码额外验证 1,934 封。预设条件下稳健方案由 87/96 至 96/96，理想方案由 72/96 至 92/96。本版本的独立复现与反例责任通过。
