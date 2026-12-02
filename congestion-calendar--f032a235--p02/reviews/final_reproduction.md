# P02 复现与反例终验

**签发。** 受审 V3 `ca1dcb54376c2ec7041da14b9ad388ece1169529`，项目 `congestion-calendar--f032a235--p02`。独立复现评审 `/root/science_final` 于 2026-12-02 02:06 UTC 开始从 Git 归档重跑。环境为 Linux 6.18.64 x86_64、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0，单线程数值库。复核前读过方法初审回执、文献审查、V1 的错误选择输出及 V3 历史回放日志。本报告中的数值来自本轮运行。

## 重放

在仓库执行 `git archive ca1dcb54 congestion-calendar--f032a235--p02 | tar -x -C "$out"`，进入提取的项目。 `review` 指本评审所在目录，`raw` 指带官方原始输入的 `/workspace/scratch/f032-psplib`，`out` 为 `mktemp -d` 的输出。全部命令、路径、环境与逐文件 `cmp` 结果见 `final_replay.sh`、`final_replay.log`；独立算法及输出见 `final_oracle.py`、`final_oracle.log`。

```bash
python v0.py
python -m unittest -v
python experiment.py --out "$out/data"
python "$review/science_r_oracle.py" .
python psplib_j30.py "$raw/j30.zip" "$raw/j30opt.txt" "$out/data/j30.csv"
python "$review/final_oracle.py" results "$raw"
```

9 项测试通过。V0、内部训练/留出/精确求解及外部 J30 共 11 份再生文件逐字节一致。原始 ZIP SHA-256 为 `acd65524b95108a7ba08c1e512ffc6d028e9ba86a2a898b4462f71953e0f8467`，OPT 文件为 `9036456d909d5d2102975c13dd6fe36fe503b3ed1df5b91fa652aa7dc9648ee3`。

## 反例与问题闭环

1. V1 的首步打印 `switch => scarce B x`、`scarce => scarce A x`。这次对容量 2⁵⁴ 的原输入打印 `switch => tail A x`、`scarce => scarce B y`。精确压力比较恢复了门槛两侧以及最高压力资源的预期决策。独立时间索引二进制 MILP 的 16 个零间隙最优工期全部等于项目枚举上下界。
2. 独立按行重算 288 个留出实例。单次相对收益 0.4455231612%，60 胜、197 平、31 负；四次取优为 −0.0387214498%，53 胜、196 平、39 负。冻结协议的分格成对重抽区间为 [0.2129527715%, 0.6929575802%]。四次预算变号已写进 V3 README。
3. 评审另行编写解析器、精确有理压力的优先选择和逐期剩余容量插入代码，不导入项目模块。对 480 个 J30 实例逐行比对官方最优和两个确定性策略，共核对 960 个完工期。切换触发共 4 次，唯一工期差异是 j3013_8.sm 从 123 到 118。各有 246 次单遍、254 次四随机遍取优命中最优。内部四次包含确定性首遍，J30 四次为随机平局种子 0–3；两份四遍结果各自比较等预算方法。

**结论。** 复现支持在预设合成留出分布内反驳 3% 改进目标。J30 的 479 个确定性平局和一个改善支持对该固定套件的描述。
