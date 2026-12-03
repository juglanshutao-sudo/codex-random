# P16 独立系统评审

## V1 · 9bfea248147f9949837f8fd29b964bf2a9ce3f4c

2026-12-03 UTC，Python 3.12.14。项目目录对该提交的 git diff 为空，将提交树内 18 个文件复制到临时目录，逐一核对 Git blob 哈希。查阅 README、SOURCES、EXPERIMENT、machine.py、oracle.py、replay.py、test_replay.py。另查 Edinburgh HASE 的 Common Data Bus 和 Reservation Stations 段落。HASE 依功能部件定优先级、寄存器和站按标签匹配；项目明定最老结果先广播，并按固定整数延迟和非流水建模。下列拍数只针对项目的四段更新顺序。[爱丁堡 HASE 说明](https://www.icsa.inf.ed.ac.uk/research/groups/hase/models/tomasulo/tomasulo.html)

| 实际命令与检查 | 实际结果 |
|---|---|
| `python -B test_replay.py`；`python -B evidence/v0.py`；`python -B replay.py examples/same-register.asm --json > ../review-same.json` 并 cmp evidence/same-register.json | 7 项通过，含 160 个固定种子程序。取消写回守卫令 R1 错为 6，保留守卫得 9；完整 JSON 逐字节相同。 |
| 对 same-register.asm 执行普通回放、--cycle 3、--cycle 8、--mul 2 | 第 3 拍 R1 的所有者 I3，I2 等 I1。第 8 拍 I1=6 跳过 R1、唤醒 I2.A；R1/R6/R7=9/10/7。乘法改两拍后 10→7 拍，终值同前。 |
| bus-duel.asm 传 --mul 2，分别使用 --buses 1 和 2 | 第 3 拍双完成，第 4 拍均可广播；单总线第 5 拍结束，双总线第 4 拍结束。 |
| 只有 `.init R0 -8` 的文件，普通回放与 --cycle 1 | 普通回放 0 拍，终值保留 R0=−8。查询第 1 拍退出 2，诊断实际是“cycle outside completed trace (1..0)”。 |

### 独立预测：两条过时的写者同拍向同一目的广播

```text
.init R1 3
.init R2 5
ADD R4,R1,R2
MUL R4,R1,R2
ADD R5,R4,R4
SUB R4,R5,R4
```

顺序手算四个值 8、15、30、15，终态 R5=30、R4=15。执行 `python -B replay.py ../new.asm --add 3 --mul 2`，再加 `--buses 2` 并查询 `--cycle 5`。I1 和 I2 第 4 拍同时完成，此时 R4 最新写者已是 I4。双总线第 5 拍两次写 R4 都正确跳过；I2 同时唤醒 I3.A、I3.B 和 I4.B。该拍末 I3 的操作数是 [15,15]，I4 的是 [I3,15]，R4 的标签仍为 I4，寄存器文件值仍为 0。I3 到下一拍才开始。宽度 1 和 2 分别执行 14、13 拍，均和手算相符。同程序加 --stations 1，第 3、4 拍 I3 停发，第 5 拍可利用刚释放的站。顺序解释器与调度器分别实现整数回绕和执行，没有共用算术函数。

### 零拍程序的周期提示

空程序是说明中明确支持的边界。它的确没有第 1 拍可查，但错误给出不可能的合法区间 1..0，无法据此调整为有效输入。改进判据为空轨迹直接说明本程序未执行周期；对于非空程序保留 1..N 的实际范围和错误退出码。核心运行未见与公开的调度模型不符；输入仅限 16 个整数寄存器的直线程序，本轮没有据此推算历史机吞吐量或大型工作负载的资源需求。
