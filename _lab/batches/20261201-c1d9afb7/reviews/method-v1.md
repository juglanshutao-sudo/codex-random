# V1 独立方法与交付审查

2026-12-01 UTC，审查人 /root/review_method，未参与实现。P01 至 P04 以方法审查为主，P06 以实际命令与文件为主。四组预注册主判据均由独立算法复现。P01 任意输入的欠采样、P06 的 RIFF 边界误拒和中断后半成品发布均可重现，提交给批次负责人处理。

## 快照、环境与复现

审查对象为 Git 对象 `04e681bf717de2c3c6f33fc8bdf8f0669c002bb0`。P06 与 `0b14b7ba9ca6e371e686ac2e142e4c92de49ef12` 的项目内容相同。四份预注册来自共同的较早提交 `9034112ebf0e8971fd71e2d7530d69cf41f0930b`。逐文件比较返回 0。V1 的目录提交依次为 P02 056c70c、P06 0b14b7b、P01 b344129、P03 b9d7cab、P04 ea68d69。提交顺序与已存探查范围相容。提交时间无法证明开发者从未在未留档的环境查看结果。

Linux 6.18.64 x86_64、CPython 3.12.14、FFmpeg/FFprobe 7.1.5-0+deb13u1、Git 2.56.1。在临时目录解包提交，避免其他并发修改。以下命令以 Bash 执行；复现到空目录时，所有 cmp/diff 均退出 0。

```bash
cd /workspace/lab-current
git diff --exit-code 9034112 04e681b -- */docs/PREREGISTRATION.md */docs/preregistration.md */docs/protocol.md */protocol.md
git diff --exit-code 0b14b7b 04e681b -- 'splicemark-bwf*'
mkdir -p /tmp/c1-rev-method
git archive 04e681b -- *--c1d9afb7--p0[12346] | tar -x -C /tmp/c1-rev-method
cd /tmp/c1-rev-method
for pr in *p0[12346]; do (cd "$pr" && python -B -m unittest -q); done
(cd *p01 && python -B fringe.py study --out ../r1 && cmp evidence/grid.csv ../r1/grid.csv && cmp evidence/verdict.json ../r1/verdict.json)
(cd *p02 && python -B orbit.py study --out ../r2 && diff -qr evidence/primary ../r2)
(cd *p03 && python -B bench.py sweep ../r3 && cmp evidence/cells.csv ../r3/cells.csv && cmp evidence/summary.json ../r3/summary.json)
(cd *p04 && python -B experiment.py > ../r4.json && cmp evidence/experiment.json ../r4.json)
(cd *p06 && python -B splicemark.py assemble --mode intersection -o ../r6 demo/inputs/boom.wav demo/inputs/room.wav && diff -qr demo/overlap ../r6)
ffprobe -v error -show_entries stream=codec_name,sample_rate,channels,duration_ts:format_tags=time_reference,date,creation_time -of json r6/audition.wav
```

原项目测试 P01 9 项、P02 5 项、P03 6 项、P04 4 项、P06 5 项，均通过。独立核查在同一临时目录执行 `python -B methods.py`、`python -B bwfchecks.py`、`python -B interruption.py`。脚本 SHA-256 分别为 `c96091071293e48cbaabb15f402a91168fd225d72aaba60d1cc9df8d0056881f`、`87da2b6dd218ba8cc1b4680715d4be8cff33fe88f8f517184ceb5174df53e900`、`8ed4adda6288e23cf3b43cf4ab2feec73dfde9b49eb721c7361aee5b351bcb85`。三份临时脚本均由审查人编写。下文给出输入构造、算法和主要数值，便于另写复核程序。

## P01 薄膜光学

实现与协议的膜、非相干两界面多次反射、波数均匀带、105 个配置及三个积分格数相符。两种描述比较同一组介质与界面，透射功率独立计算。非相干对照在零膜厚的适用性已在协议说明。无拟合或随机选取。H2/H3 选择了整周期与非整周期作为机制示范，支持对该模型的存在性结论。

独立解析计算避开等距相位采样。设 q=r01·r12，Tinc=(1−r01²)(1−r12²)/(1−q²)，第 j 阶相位平均因子为 cos(jπm) sinc(jπmb/2)，sinc(x)=sin(x)/x，sinc(0)=1。透射带平均为 Tinc 乘以 1+2Σ(−q)^j cos(jπm) sinc(jπmb/2)，取至 j=59。注册网格 |q|<0.1，舍弃项低于双精度分辨率。用 R=1−T 与归档的直接振幅反射比较。105 格 1024 点输出对连续平均的最大差 4.15191445×10⁻⁷。H1 R=3.4267557271×10⁻⁶，基线高 0.02020067613。H2 差为 0。H3 差为 0.02540697216。三个判据通过。

**M01，中等，V1 待改。** 输入 n₁=2.4、m=16384、λ₀=550 nm、n₀=1、nₛ=1.5、b=0.25 时带内有 2048 周期，连续平均 R=0.20661157024793386。512 和 1024 点同报 R=0.04，2048 点又报 0.34430708285。两个格数的相同结果会误导 CLI 使用者。建议在单例结果标示每周期采样密度及欠采样，或给出独立积分交叉检查。此例超出注册网格。

```bash
cd /tmp/c1-rev-method/*p01
python -B - <<'PY'
from optics import Film, summarize
f=Film(1,2.4,1.5,16384*550/(4*2.4),550,.25)
for n in (512,1024,2048,8192):
    s=summarize(f,n)
    print(n,s['R'],s['R_incoherent'],s['roundtrip_cycles_in_band'])
PY
```

## P02 调度

逐环境、重复号和类别独立重建 SHA-256 派生种子，使用 −log(1−U)/λ 重造每段泊松到达，段末丢弃越界的等待量，下一段重新采样。核对全部 384 个不同种子及 192 个轨迹摘要。对每次开工枚举所有已到达的候选，按有效优先级、到达和 ID 取最小，比较实现的双队首算法。调度候选只含已到达者，三个策略共享相同工作量并排空全部任务。

独立重算 131232 次调度、1152 行每行的七个统计值，最大差为 0。P95 使用逐轨向上取整秩；96 对突发轨迹均有两类。低类改善和高类成本各有 96 个严格正值，配对中位数分别 119.1403992024、22.0772688441。192 条轨迹三策略总等待最大极差 1.81898940355×10⁻¹²。H1 至 H3 通过。FIFO 和轻载对照均保存，有限时间内的长等待不能获知无限等待。单位时长使忙期内所有策略拥有相同开工时刻，无证据支持变服务量下同样的总等待不变量。未发现需修改的 V1 方法问题。

## P03 控制

按预注册重建全网格与三个控制器。温度用 T_next=E+(T−E)exp(−1/τ)、E=23+g·u[t−delay] 更新，负下标的命令置零。控制器先根据当前测量下令再更新积分。噪声在每个策略开始时按给定种子复位；测量依赖各自真实状态，种子相同确保外加噪声配对。仅用开采样时刻真实温度对切换后 600 个样本计分。用前一时刻指令重算行程，遍历尾段独立确定最终连续稳定时间。64 个长工况和 64 个短工况各有三种控制器；主要阈值只对长工况 tracking 与同工况 plain 打分。

384 行连续指标的最大绝对差 4.55×10⁻¹¹；高限制释放及稳定时间（含删失）全部相同。64/64 长工况改善至少 20%，16/64 短工况恶化。相同增益和限制是公平的固定控制器对照；没有为每种控制器另行优化，因此不能从该设计推断最佳控制器或真实硬件上的改善率。未发现需修改的 V1 方法问题。

## P04 编辑距离

基线和带状方法使用短串作列、相同码点与单位成本，对主样例均无前后缀修剪或早停。长度差拒绝单列记录。主样例的四次哨兵替换有确切距离下界，远样例所有字符均需修改。按预注册公开全部六项主要条件并分别比较其格数和行槽；指标范围限于内部递推及逻辑列表长度。

另写 Myers 位向量距离算法，用 Python 整数表示整条位列，不调用任一行递推实现。全部 27783 次二元有序阈值查询一致。种子 58391，350 对从 a、b、é、组合重音、🌑、🎬 生成的变长字符串，长度 0–41、k=0–29；完整及阈值答案、逐格计数、相邻两行宽之和的峰值均一致。k=4 等长时带格数 9n−20、峰值 18。n=256/512/1024 对应 2284/4588/9196 格，对照 65536/262144/1048576，峰值对照 514/1026/2050；六项两个 5% 门槛均通过。无训练拆分或数据剔除。未发现需修改的 V1 方法问题。量化证据只涵盖固定几何和码点模型，未量测速度、RSS 或自然语言分布。

## P06 广播 WAV

从用户入口分别运行 plan 和 assemble。为避免同源偏差，以独立的 struct 打包器构造带奇数 JUNK 块的经典 PCM 与 extensible PCM，bext v2。192 kHz 的单声道 A 从 2024-02-29 午夜之前 1002 帧开录，共 95003 帧；双声道 B 从 2024-03-01 午夜开录，共 92003 帧。按 B、A 顺序输入。A、B PCM 分别取 Random(15)、Random(57) 的全幅随机字节。每种位深每种模式均跨过输出块边界，24 位还覆盖奇数数据块和填充。按逐帧公式生成期望输出，检查对应区间、声道、样本时码、PCM SHA-256、RIFF 长度与元数据，另用 FFprobe 读元数据并由 FFmpeg 解码全部字节。

| 位深 | union 帧数 / 解码字节 | intersection 帧数 / 解码字节 | 逐字节及清单 |
|---|---|---|---|
| 16 | 95003 / 570018 | 92003 / 552018 | 通过 |
| 24 | 95003 / 855027 | 92003 / 828027 | 通过 |
| 32 | 95003 / 1140036 | 92003 / 1104036 | 通过 |

共复核 5049162 字节。union 时码 16588798998，FFprobe 报 23:59:59，intersection 为次日 0。日序号 × 86400 × 192000 在本例超过 2⁵³，样本对齐仍精确。额外以 FFmpeg 自行编码 96 kHz、24 位、6720 帧输入，交集产出两声道，FFprobe 读回 4665600000，与生产工具输入一致。自带示例重新组装与归档逐字节相同，FFprobe 为 96 kHz、PCM24、3 声道、33000 帧、时码 4665606503。以每个声道绝对 PCM 峰值测得，输入三声道峰在 12000、5497、5497，输出均在 5497，峰值 7500000。运行环境无录音硬件；这里验证的是编码、解码、定位与字节，没有主张主观听感或独立时钟同步。

```bash
ffmpeg -v error -f lavfi -i sine=frequency=571:sample_rate=96000:duration=0.07 -c:a pcm_s24le -write_bext 1 -metadata origination_date=2026-12-01 -metadata origination_time=13:30:00 -metadata time_reference=4665600000 ff.wav
python -B splicemark.py assemble --mode intersection -o ffout ff.wav ff.wav
ffprobe -v error -show_entries stream=codec_name,sample_rate,channels,duration_ts:format_tags=time_reference,date,creation_time -of json ffout/audition.wav
```

错误路径覆盖非闰年 2 月 29 日、非法时分、当日样本时码上界、不同采样率和位深、区间刚好相接、重复 fmt、不完整 PCM 帧和未知 bext 版本九种。均以 2 退出，返回可读错误，未创建目标。已有目录的哨兵文件完好。施加 RLIMIT_FSIZE=4096 并忽略 SIGXFSZ 触发实际短写错误，退出 2，清理本次创建的目录。

**M06a，低，V1 待改。** 输出的 RIFF 长度字段实际固定开销为 670 字节；plan 的上界使用 680。50 kHz、两个单声道 PCM16 输入各一帧、同一天，第一份时码为 0。取末份时码为 N−1，则 union 将有 N 帧。N=1073741653 的实测 plan 成功；N=1073741654、1073741655 和 1073741656 的正常 RIFF 长度字段分别为 4294967286、4294967290、4294967294，却均以 2 退出。N=1073741657 的字段应为 4294967298，正确拒绝。只调用 plan，无需写 4 GiB 文件。建议由同一头布局派生精确开销并将最后可表示和首个溢出样例加入测试。

**M06b，中等，V1 待改。** assemble 直接向最终目录写 WAV。以 96 kHz、两个 24 位单声道输入各 700000 帧，时码分别为 0、80000000，启动 union；待 audition.wav 非空后对自己的测试进程 SIGKILL。观察到退出 −9，最终路径下有 262144 字节，完整文件应有 484200678 字节，无 map.json。再次运行同一命令以 2 退出，提示目录已存在。字节数随停止时刻变化。建议先在同文件系统的临时目录写齐两份文件，再以无覆盖语义发布；复测中断后的目标路径和正常并发输出保护。此处验证了进程中断，未模拟断电后数据刷盘。
