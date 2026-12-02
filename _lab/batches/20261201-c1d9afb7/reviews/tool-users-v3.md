# P05–P08 使用流程与 V1 反例终审

**四项均通过此次独立复验。** 受审公共提交为 `b80f3beff07f14aca5884bb157f7608fd17dae04`。评审人 `/root/p03` 负责本批另一个项目，未参加 P05、P06、P07、P08 的实现或修正。此次评审从该提交提取四个项目，在 Linux 6.18.64 x86_64、CPython 3.12.14 和 FFmpeg 7.1.5 上操作。下列角色为工作流模拟，未征询真实从业者意见。

| 项目与角色 | 受审目录的 Git tree | 已运行的项目测试 |
| --- | --- | ---: |
| P05 馆员 | `88d4016daf0c4c028d1ca070f676281d2cee142c` | 15/15 |
| P06 声音编辑 | `890b4bc9d7a0bccae75f64156f58095ada9f11b2` | 16/16 |
| P07 色卡审校 | `20f25f9765ed7c2326c98caef458d8abba717f40` | 14/14 |
| P08 档案交接 | `691216d1f9e7385ff3d1749b645af97c7712f56b` | 15/15 |

```sh
mkdir -p /tmp/c1-p03-review/src /tmp/c1-p03-review/out
git archive b80f3bef folio-sort--c1d9afb7--p05 splicemark-bwf--c1d9afb7--p06 swatch-ledger--c1d9afb7--p07 leaf-delta--c1d9afb7--p08 | tar -x -C /tmp/c1-p03-review/src
```

在各归档目录中执行 `PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -q`，P06 使用 `PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest -q`。独立输入、重放产物和原始重放输出放在 `/tmp/c1-p03-review`。评审自编驱动 `toolsreview.py` 的 SHA-256 是 `249961187d63fc024852c4288bb23d9b51c857ffc36e70ee2da75a541f5967d0`。本次四次驱动调用为 `python3 -B /tmp/c1-p03-review/toolsreview.py NN`，NN 分别取 05、06、07、08，各自生成临时目录下的 `NN.txt`。下述命令按各项目工作目录与相应项目的临时工作文件简写。

## P05 馆员跨批复核

阅读了 `folio.py` 的字段提取、解析异常和分组逻辑，以及 `worksheets.py` 的证据指纹与旧决定匹配。新造一份 MARC21/slim collection，两个记录同属 DLC/A，题名分别为 Estuary 和 Lagoon。第一条有 020$a 0306406152、$q cloth，另一个 020 含孤立 $q 文本 vol 2 和无代码子字段 0123。

```sh
python3 -B folio.py --json --fail-on-findings catalog.xml
python3 -B folio.py --worksheet catalog.xml
python3 -B folio.py --json --decisions decisions.json catalog.xml
python3 -B folio.py --json --output bad.json catalog.xml
python3 -B folio.py --json --output enc-result.json enc-only.xml
```

第一条命令返回 1，给出一个 `control_conflict`。规范 ISBN 为 9780306406157，限定词为 cloth。孤立限定词保留原文和位置 `020[2]$q[1]`，无代码子字段保留原文和位置 `020[2]/subfield[2]`。源文件在填写审查单前后摘要一致。把该组标成 dismissed 并填写备注，再颠倒同一来源文件内的记录顺序，读回的决定与备注均一致。把一条题名改为 Lagoon revised，读回变为 changed 并带出 prior_decision 与 prior_note。

用相同两个记录将第一条 001 改为 `A<child/>B`，返回 2 并定位 `1:1 001[1]`，输出文件缺席。另造只有 001/003、内容合法而编码声明为 Shift_JIS 的输入，带和不带输出参数都返回 2，错误行含文件名和编码原因，无 traceback，无新目标文件。三项 V1 问题均闭环。验证的有效性限于这些书目字段与决定复用语义，真实来源记录仍须馆方确认。

## P06 声音编辑交接及中断重试

阅读 `splicemark.py` 的 RIFF 长度构造、分块组装、同级暂存与排他重命名，以及 verify 对原始文件的重新寻址和按声道逐字节校验。

```sh
python3 -B splicemark.py assemble --mode intersection -o aligned demo/inputs/boom.wav demo/inputs/room.wav
python3 -B splicemark.py verify aligned demo/inputs/boom.wav demo/inputs/room.wav
ffmpeg -v error -i aligned/audition.wav -f s24le -
python3 -B splicemark.py plan --mode union a.wav b.wav
python3 -B splicemark.py assemble --mode union -o union a.wav b.wav
```

独立解码后按有符号小端 24 位数求各声道绝对样本峰值。3 个声道均在第 5497 帧，输出共 33000 帧，PCM 摘要为 `41bc36ce5474b7a87f2a2cf4f966c2a2ef2c06b317bb4423131d745be6ca6a25`，与 verify 相同。原始来源的半开区间分别是 [6503,39503) 和 [0,33000)。对临时输出 data 块从第一个 PCM 字节起算，在偏移 `9*3121+3` 处仅翻转一位，verify 以 2 退出并准确指出 room.wav、输出帧 3121、声道 2、来源帧 3121。

独立用 struct 构造两个 50 kHz、单声道、PCM16、单帧的经典 RIFF，含 602 字节 bext。第一份 time_reference=0，第二份=N−1。N 为 1073741654、1073741655、1073741656 时 plan 返回 0，帧数与 N 相同；N 为 1073741657 返回 2。没有实际写入 4 GiB。

中断实验把第二份时码改为 16000000，准备发布 16000001 帧 union。监视隐藏暂存 WAV 出现且非空，向本次测试的子进程发 SIGSTOP，确认暂停时只有暂存文件（本次 524966 字节），正式目标缺席。发 SIGKILL，进程退出 −9，目标仍缺席。同一条 assemble 命令成功重试，发布 WAV 长度 64000682 字节，与 678 字节头加 16000001×4 字节 PCM 相符。V1 的 RIFF 边界和中断占用交付路径两项均闭环。磁盘掉电、设备时钟漂移及真实录音未在本次环境实测。

## P07 色卡两次打样及半圈反例

阅读 `cgats_chart.py` 的观测条件和表结构检查、`swatch.py` 的配对/判定，以及 `colour_difference.py` 对共同正比例色度修正及精确行列式符号的处理。

```sh
python3 -B swatch.py examples/FOGRA39-seven.txt examples/press-first-conditions.csv --tolerance 2 --out first
python3 -B swatch.py examples/FOGRA39-seven.txt examples/press-retest-conditions.csv --tolerance 2 --out retest
python3 -B swatch.py ref.csv meas.csv --tolerance 50 --out angles
```

CGATS 参考表和模拟首样有 5 PASS、1 FAIL、1 MISSING、1 EXTRA，退出 1，最差编号 9，ΔE₀₀=4.09848350。复样返回 0，7/7 合格，最差编号 2，ΔE₀₀=0.58232034。两份报告均识别为 D50、2°、45/0、白衬、无偏振。

独立生成三行 CSV，参考 Lab 均为 (50,−40,20)，测量 Lab 均为 (50,40,b)。b 依次取十进制 −20.0000000000001、−20、−19.9999999999999。命令读取同样的 D50/2° 条件和相同 ID，在容差 50 下分别判为 PASS、PASS、FAIL，导出的 ΔE₀₀ 分别为 44.65751830490687、44.65751830490687、63.828851420463444。正侧扰动不再落入 V1 固定容差的错误分支，与 V1 的高精度参考方向一致。此反例闭环。这里只复验了随附原表节选与合成读数，没有新的实物测色。

## P08 两版档案、核签与同时写入

阅读 `leafdelta.py` 的描述符相对遍历、扫描前后指纹和第二遍遍历、对象图完整性校验，以及默认硬链接发布和显式替换。创建 plate（文本 one）、label 与 reserve（均为 museum），及指向 absent 的悬空链接。

```sh
python3 -B leafdelta.py scan tree manifest.json
python3 -B leafdelta.py verify manifest.json --tree tree --root "$TRUSTED" --json
python3 -B leafdelta.py scan tree revised.json
python3 -B leafdelta.py diff manifest.json revised.json --json
python3 -B leafdelta.py verify manifest.json --root "$WRONG" --json
python3 -B leafdelta.py verify bad.json --root "$TRUSTED" --json
```

六个独立进程向同一新路径并发执行第一条命令，退出码按启动次序为 2、0、2、2、2、2。唯一发布者打印的根为 `8e3899dc8f309d5dae7b453afe9477c4021487de8d9c6f3de7b8eed839259fd2`。用其作为 TRUSTED 核对实体树和清单，返回 verified/0。以一行已有手工备注为目标，scan 退出 2，备注 SHA-256 保持 `8bd1c882789f6c890222fa208e6b430275fe3ec2de32023e43352fb563c2ea12`。把指向备注的符号链接当目标，默认命令退出 2 且链接仍有效；显式 --replace 把链接路径变成清单，原备注摘要仍一致。

重命名 plate→image、label→tag，diff 给出一项唯一 move 及一项 ambiguous（两个版本中同内容均有两份）。verify 对已修改实体树返回 tree_changed/1，首项为新路径 image。输入 64 个 f 作为 WRONG，返回 root_mismatch/3。篡改清单中一个文件的 bytes 而保留对象键，返回 invalid_snapshot/4，原因是 object digest mismatch。

为核对扫描期间的真实修改，向树中加入 96 MiB 稀疏普通文件 z-slow，并在稳定时创建基准清单。启动 verify 后监视该子进程 `/proc/PID/fd`，当其打开排序靠后的 z-slow 时，将先前已读的 image 由 one 改成等长的 two。命令返回 scan_failed/5，详情为 `changed during scan: 'image'`。重新运行静态比较与发现运行中的变化有不同退出状态。V1 误覆盖风险闭环，外存根与实体对照均通过本轮复验。本地目录双遍读取提供变化检查，无法提供文件系统的事务快照；本轮也没有验证网络文件系统的并发语义。
