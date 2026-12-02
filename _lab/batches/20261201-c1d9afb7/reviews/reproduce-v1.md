# P01–P04 独立复现与反例审查 · V1

审查人 `/root/review_reproduce`，未参与开发。对象为 `04e681bf717de2c3c6f33fc8bdf8f0669c002bb0`。2026-12-01 在 Linux x86_64、CPython 3.12.14 下从 Git 快照运行。结果写入新建的 `/tmp/c1-rev-repro/out`。四个项目的全部主要结果与快照内归档逐字节一致。下列实验只验证给定软件和模型。

## 环境与命令

从 `/workspace/lab-current` 提取指定版本。后续各段命令分别在对应项目的快照目录执行，`OUT=/tmp/c1-rev-repro/out`。对四个目录各运行 `python3 -B -m unittest -v`，P01/P02/P03/P04 分别通过 9/5/6/4 个测试。以下是本次实际命令，统一以 `$OUT` 缩写输出目录。

```sh
mkdir -p /tmp/c1-rev-repro/src /tmp/c1-rev-repro/out
git -C /workspace/lab-current archive 04e681b fringe-wash--c1d9afb7--p01 queue-orbit--c1d9afb7--p02 steady-slew--c1d9afb7--p03 edit-corridor--c1d9afb7--p04 | tar xf - -C /tmp/c1-rev-repro/src
OUT=/tmp/c1-rev-repro/out
```

## P01 · Fringe Wash

```sh
python -B fringe.py study --out "$OUT/p01"
cmp evidence/grid.csv "$OUT/p01/grid.csv"
cmp evidence/verdict.json "$OUT/p01/verdict.json"
python3 -B fringe.py case examples/one-cycle.json --samples 32 --spectrum "$OUT/p01/spectrum.csv" > "$OUT/p01/case.json"
cmp evidence/spectrum-example.csv "$OUT/p01/spectrum.csv"
cmp evidence/case-example.json "$OUT/p01/case.json"
```

105 组、315 行的 grid.csv SHA-256 为 `7e48ca54c6e3ca67d37381b00052ec09be26ba88f0a25655714983cb0e3a7a74`。H1 的平均 R 为 0.0000034267524595，基线高 0.0202006761；H2 的绝对差为 0，H3 为 0.02540702260342048。512 到 1024 点的网格最大差为 1.2457087274×10⁻⁶。

**独立积分。** 用两界面的振幅反射系数 u、v 导出解析带均值。中心往返相位为 c，全带相位半宽为 h。在均匀相位区间内，R 的均值为 `1 − [(1−u²)(1−v²)/(1−u²v²)] × [1 + 2Σ_q (−uv)^q cos(qc) sinc(qh)]`，其中 sinc(x)=sin(x)/x，sinc(0)=1。独立以 q=1…54 逐行复算全部 105 个最终单元，1024 点 R 的最大绝对偏差为 4.1519144453×10⁻⁷。该模型和折射率下级数绝对收敛。

**问题 P01-R1，普通优先级，负责人 P01。** 自定义整周期反例让粗网格、细网格和守恒检查同时给出可信外观。执行 `python3 -B -c "from fringe import case_at; from optics import summarize; f=case_at(2.4,32768,.25); print([(n,summarize(f,n)['R']) for n in (512,1024,4097)])"`。带宽跨 4096 周期，512、1024 点均返回 0.039999999999999994，逐点能量残差仅 2.22×10⁻¹⁶。整周期真值为 0.20661157024793386，4097 点给出 0.2066115702479538。读者只把采样翻倍仍会误差 16.66 个反射率百分点。建议在单例输出中提供每周期样本数与混叠诊断，或给出解析参考和可直接运行的反例，并覆盖相同网格读数掩盖误差的情况。**结论**：冻结网格支持 H1、H2、H3。数值误差界限属于给定带形与网格。

## P02 · Queue Orbit

```sh
python3 -B orbit.py study --out "$OUT/p02"
diff -r evidence/primary "$OUT/p02"
python3 -B orbit.py replay --witness --out "$OUT/p02-witness"
diff -r evidence/witness "$OUT/p02-witness"
python3 -B orbit.py replay --input "$OUT/p02-witness/arrivals.csv" --out "$OUT/p02-roundtrip"
```

四份主结果均相同，paired.csv SHA-256 为 `48fc341f60c672c1e0f264a063d29267cf28b98e4ff066e3b3d1ad67f9a54bd7`。从该表重排 96 个突发差值，低类收益/高类代价的正值均为 96，配对中位数分别为 119.1403992024 和 22.0772688441。区间取第 38 和 59 顺位，连续分布下实际二项覆盖率约 96.845%，邻近更窄区间约 94.809%。重算两端点为 [117.0869430979, 124.0302097826]、[20.9392079914, 23.7247804200]。全 192 条的等时长总等待最大极差为 1.8189894035×10⁻¹²。

**独立调度与条件反例。** 用根 900001，两种负载各重 0…7，在每次调度时扫描全部已到达作业，用“有效类别、原始到达、ID”排序；三种策略、年龄 0/3/12/50 的 192 次调度序列及开工时刻与双队列实现全部相同。手工变服务时间输入 `(0,0,H,1),(1,0.1,L,0.25),(2,0.2,H,10)` 的 FIFO 总等待为 1.95，严格优先及老化均为 11.7，重现 H3 的等时长适用边界。

**问题 P02-R1，普通优先级，负责人 P02。** 上述 witness 导出再导入后，198 个调度记录的数值字段、类别、ID 和策略逐项相同。两条 CLI 却给出不同轨迹摘要，分别为 `16150f65ac35c79de9389dff9c013b75eb608a50fc2941915baf6059c37315ea` 和 `b23d9f9011a7ff13e301529705daf025678ce3d3202d64e43ab3e4f1c8f631d4`。内置 witness 对整值使用 int，读 CSV 后时长与到达变为 float，JSON 数字的序列化形式进入摘要。修复时应统一轨迹数值字段的摘要表示，添加“内置 witness → CSV → replay”往返测试并复查主实验摘要。**结论**：H1–H3 均在冻结的有限负载上获得支持；问题影响可交换轨迹的身份核验。事件处理每步 O(1) 的说明适用于排好序的两队列，不包含输入排序与结果统计。

## P03 · Steady Slew

```sh
python3 -B bench.py sweep "$OUT/p03"
cmp evidence/cells.csv "$OUT/p03/cells.csv"
cmp evidence/summary.json "$OUT/p03/summary.json"
python3 -B bench.py trace h30-g92-t120-d0-n7 "$OUT/p03/brief.csv"
cmp evidence/brief-trace.csv "$OUT/p03/brief.csv"
python3 -B bench.py trace h420-g92-t175-d16-clean "$OUT/p03/long.csv"
cmp evidence/long-trace.csv "$OUT/p03/long.csv"
```

逐工况 cells.csv SHA-256 为 `a8e032ec5026484c79683df14f732a077c0e1ca42c6933537d8e33d45bca51e2`，384 次仿真产生 128 个三方配对单元。独立按 CSV 中目标 45 °C 的 600 个样本分别累加绝对真实温差、求首次离开上限、倒查最后一个带外样本并检查 30 s 末尾。长例普通/条件/反算 IAE 为 11557.53457/1997.30598/1440.93792，释放时间为 385/0/0，稳定时间为未确认/420/254。短例 IAE 为 1397.35842/683.13616/1719.82621，释放时间 66/0/0，稳定时间 426/228/403。

**边界 P03-R1，探索项，负责人 P03。** 在同一 64 个长驻留条件中，单独变化反算跟踪时间 T。调用 `score(c, simulate(c,'tracking',T))`，逐个与 `score(c, simulate(c,'plain'))` 的 IAE 做比。T=1、15、45、114.285714 s 都有 64/64 个单元达到 20% 门槛，中位改善依次为 87.21%、89.02%、87.49%、90.25%。T=100000 s 时 0/64 达标，中位改善为 0，说明冻结的 45 s 不能代表任意跟踪参数。若添加灵敏度研究，保留本组无效设置作为对照并标记探索性。**结论**：H1 在指定 45 s 的枚举工况中得到支持，短驻留另有 16/64 个工况恶化，最差增加 23.077%。结果描述合成闭环的确定性工况，未测量实际加热器。

## P04 · Edit Corridor

```sh
python3 -B experiment.py > "$OUT/p04.json"
cmp evidence/experiment.json "$OUT/p04.json"
python3 -B corridor.py kitten sitting -k 2 --compare > "$OUT/p04-demo.json"
cmp evidence/demo.json "$OUT/p04-demo.json"
```

主 JSON SHA-256 为 `82b32bf4bbc9a0fb71e42ce7bd170cfe41a4a1e231835c16092d4b2930007f19`。27,783 次阈值、18 个构造条件及 225 个编辑图交叉检查均成功。k=4 下，256/512/1024 长度的带状计算各做 2,284/4,588/9,196 次递推，峰值都是 18 个行槽。

**独立距离与计数。** 用任意精度整数的 Myers 位向量算法独立计算全局距离。令 `r=random.Random(4471)`，用 `''.join(r.choices('abcd🙂界́',k=r.randrange(22)))` 连续生成 800 对码点串。逐对测试去重的阈值集合 `{0,1,max(0,d-1),d,d+1,r.randrange(22)}`。独立枚举满足 |i−j|≤k 的内部坐标和相邻两行宽度，应用长度拒绝与空输入约定。4,604 次距离、格数和峰值行槽均相同。

**边界 P04-R1，探索项，负责人 P04。** `python3 -B -c "from corridor import band,full; a='a'*32; b='b'*32; print(full(a,b),[(k,band(a,b,k)) for k in (4,16,31,32)])"`。k=4 有 268 格/18 槽，k=16 有 784 格/65 槽；k=31 时仍拒绝，但已经用尽基线的 1024 格和 66 槽。即使 k 小于串长，工作与存储优势也可能全部消失。可将 k=n−1 纳入宽度边界测试。**结论**：H1 与六个主对照的 H2 得到支持。计量的是递推次数与逻辑行槽，结论没有涉及墙钟、RSS 或生产语料。

审查人只写入本审查记录。以上 P01/P02 两项可在后续实现修正后独立复测，P03/P04 的边界为探索结果。
