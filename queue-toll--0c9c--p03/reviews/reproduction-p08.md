# Queue Toll 独立复现 · P08

评审 /root/p08 未参与 P03 实现。对象为负责人交付的 V1 d9a41984。Python 3.12.14，2026-12-02。执行 sha256sum -c evidence/v1.sha256，5 项均相符。完整领域范围是两窗口、离散时间及公开规则，未观察真实顾客。

## 重现

在项目目录执行下列命令，用 diff -qr 对 case 目录、cmp 对两份 sweep CSV 比较，三次比较的退出码均为 0。预设 48 种子结论和发布的 1,152 行逐种子数据可重现。

```sh
python3 lab.py case --input examples/counter.csv --walk 2 --out /tmp/queue-review-case
python3 lab.py sweep --out /tmp/queue-review-sweep
diff -qr results/example /tmp/queue-review-case
cmp results/summary.csv /tmp/queue-review-sweep/summary.csv
cmp results/replicates.csv /tmp/queue-review-sweep/replicates.csv
```

独立小例 oracle 按到达顺序，在每一票给两个窗口中可最早开工者更新 available，逐人比较 pool 的 start。五人到达向量 00000、00112、12345 各交叉服务时长 1/2/5 的全部五元组。3×243=729 例全部一致。

## 拥塞与反例

100 人同时抵达、服务均 4，步行 0/2/6 的四策略均零换队，平均等待 98、最大 196、清空时间 200，和并行成对服务的解析结果一致。另取第一人 (arrival=0, service=80)，再对 i=1..100 取 (i//2,1)。步行 2 时 pool 与 guarded 的平均等待同为 23.267，但最大等待分别为 40 和 79。static 平均 25.495、最大 79。建议在拓展版保留可重放的尾部反例，解释相同的平均数能遮住哪些人仍受长单影响。

## 待修正的输入保护

用副本实测，将合法输入命名为输出文件名时，case 会无提示覆盖输入。将 examples/counter.csv 复制到临时目录的 people.csv 后，以该 people.csv 作为 --input，并以其父目录作为 --out。程序返回 0，原始 SHA256 为 076db99f409ed7a8fba609e1c260f5db758084e97ff0326e3477d295527cb1fb，运行后变为 5569a39e856e3448b6f5260566cd7ec8a126d851088dda3c8ec197de4a2b4442。原始 2 列变成 10 列，已无法直接按原命令再跑。请在任何输出写入前检测源与目标为同一文件的情况（包括路径别名），保留原始内容、用可读错误退出。验收时复查普通运行仍可覆盖旧结果，并用冲突路径和别名重验原输入字节。独立复验待开发者提供新版。

## V2 复验

实测 lab.py SHA256 为 1ba4cde9087fad9b8b27f0eff6c8d9d70abca26613eb4d22c3a91535dc58fdfc。对原输入同一路径、目标 people.csv 为指向源文件的软链接、目标与源是同一 inode 的硬链接三个独立临时目录重验。三个命令均返回 2，显示 input is also output，源字节未变，目录中未写任何其他结果。在无冲突目录连续两次用默认 walk=2 运行公开小例，四份结果与发布结果均逐字相同。V1 输入覆盖阻断项已关闭。V3 新研究结果须另核对。

## V3 终审复现

对冻结 ca3c2cf 执行 sha256sum -c evidence/v3.sha256，14 项全匹配。重跑 passenger.py 的 3 号票，两分钟步行，stdout 与存档逐字相同。再从独立生成的 case --input examples/long-head.csv 的 people.csv 按 policy 拆分，直接用「到达晚于 3 号、开工早于 3 号」统计，pool 下 3 号等 1 分钟、0 人越过；guarded 下等 79 分钟、78 人越过（开头票号 4、5、6、8，末尾 97–100）。两者 101 人均值同为 23.267，最大值确为 40/79。对 V3 重跑本评审独立 pool oracle，729 例通过。重跑 audit.py --out 临时目录，cohorts.csv 和 cohort-replicates.csv 与发布文件逐字相同。此项实际复现、V2 源数据保护与 V3 尾部见证通过。结论限于预设模型及样本。
