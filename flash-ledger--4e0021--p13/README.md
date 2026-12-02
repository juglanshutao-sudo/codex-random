# Flash Ledger · 断电后的循环日志

给嵌入式日志维护者的离线故障注入工具。输入一段事件和模拟 NOR 几何，在每一次编程和擦除的每个顺序字节边界切断电源，从介质镜像重启，并与应用层已经确认的记录逐条核对。输入、导出和复查均可在本机完成。

## 开发目标与验收条件

2026-12-01 UTC，负责人 /root/flash，项目 20261201-heliograph-4e0021-P13，目录 flash-ledger--4e0021--p13，类别 G。

1. 应用承诺保存最近 K 个事件及其序号。追加尚未返回时，重启可看到追加之前或之后的完整窗口。返回成功以后只允许追加之后的窗口。窗口按事件顺序比较编号和载荷。
2. 构造至少两扇区的样例，跨越物理回绕。对每个无故障追加前缀，检查下一次追加的每个擦除、编程字节切点以及返回成功之后的镜像。正确适配器的违例数目标为 0。已发布的旧窗口在切换期间仍能读取。
3. 负对照将扇区的提交标记移到复制之前。它应出现可重复的窗口缺失。导出最早违例镜像，再离线解码确认。
4. 核对中断后的重新追加、不同载荷、非法几何、越界程序操作和 0→1 编程错误。完整工具只依赖 Python 标准库。

## 公开工作流与实现选择

2026-12-01 UTC 检查了以下公开资料。三个来源演示了实际项目的测试或存储工作流。本项目推断，维护者需要同时看到切点、确认边界和恢复值，才能定位日志轮换中的故障。此推断来自文档，没有开展用户访谈。

- Zephyr NVS 先写数据，再写元数据。启动时忽略缺失/错误的元数据，并在擦除前保留所需值。它的每个 ID 保存最新值，本文的事件日志以有界时间窗口定义应用层正确性。[Zephyr NVS](https://docs.zephyrproject.org/latest/services/storage/nvs/nvs.html)
- littlefs 的启动计数器示例用 close 提交文件更新，测试套件提供可重放的失败 ID 和磁盘转储。这里把已提交但应用尚未收到返回值的时刻单列出来。[littlefs README](https://github.com/littlefs-project/littlefs)
- littlefs 的 emubd 配置区分程序单元和擦除块，允许按操作计数触发断电以及改变写入顺序。本实验明确另设每次调用内从低地址开始的字节前缀故障，测量该模型中的窗口恢复。[lfs_emubd.h](https://raw.githubusercontent.com/littlefs-project/littlefs/master/bd/lfs_emubd.h)

## 五分钟复现

在本目录使用 Python 3.10 或更高版本，本次实测 CPython 3.12.14。示例是原创的烤箱事件，不含真实设备数据。

```sh
python ledger.py sweep examples/oven.json --output /tmp/flash-good.csv
python ledger.py sweep examples/oven.json --adapter publish-first --output /tmp/flash-bad.csv
python ledger.py replay examples/oven.json --adapter publish-first --append 4 --cut 20 --image /tmp/flash-cut.bin
python ledger.py recover examples/oven.json /tmp/flash-cut.bin
python -m unittest -v
```

前两条各输出 748 行 CSV（另有列名行），摘要写到标准输出。正确策略违例 0 行。负对照违例 216 行。第 4 次追加的切点 20 是最早的违例，位于从地址 144 开始的发布标记写完的时刻。此时此前已确认序号 1–3，承诺保留最近两条。允许窗口为“2 preheat 80C，3 sample A in”或“3 sample A in，4 hold 12m”。重启却选中了第 1 号扇区，代数 2，读出空窗口。CSV 中 before、after 和 observed 三列均为 JSON，含序号与原始字符串。ack 行只允许 after。begin 行与最后一个写字节/收到成功返回之间的差异也有记录。

命令退出状态为 0（通过/成功解码）、1（测到违反承诺的切点，仍会写出结果）、2（无效输入或文件错误）。上例第 2、3 条按设计返回 1。结果已保存在 [正确矩阵](evidence/commit-last.csv)、[负对照矩阵](evidence/publish-first.csv)、[首次失败记录](evidence/first-failure.json)、[原始镜像](evidence/first-failure.bin) 和 [独立进程重启输出](evidence/remount.json)。输入路径和输出路径须不同。

## 输入、布局与恢复算法

示例的 [JSON](examples/oven.json) 定义两个扇区，每个扇区三个帧槽，应用窗口为两个事件，每次编程单位为四字节。可选 sectors=2…32、slots=1…64、retain=1…slots、unit∈{1,2,4,8,16}。events 是非空数组，单条 UTF-8 最多 18 字节，可重复或为空。添加与删除业务对象可以编码为普通事件，恢复接口输出事件窗口。序号从 1 开始，耗尽 64 位无符号空间时报错。载荷不参与排序。输出 bin 是裸镜像，解码时须提供导出时使用的几何。

每个扇区依次容纳头和固定长度帧。整数采用小端。头的主体由四字节 FLH1 与八字节代数组成，后随四字节 CRC-32 和一个程序单元的全零提交标记。帧则由八字节序号、两字节 UTF-8 长度、18 字节载荷区（余量填 FF）、四字节 CRC-32、一个程序单元的全零标记组成。CRC 覆盖标记前的主体，不覆盖 CRC 本身。示例每扇区 128 字节，镜像共 256 字节。

1. NOR 初始全 FF。编程只能清位、按单元对齐，擦除以一个完整且对齐的扇区为单位。一次调用被截断时，只有从起始地址到指定边界之前的字节完成，之后的字节保持原值。
2. 重启只看介质。选取具有有效头、校验和、标记且代数最大的扇区，依次解码连续帧，遇到无效或断号帧即停止。对外返回最近 K 条。未形成有效头时，初始日志为空。
3. 下一个帧槽若干净可用，按主体、帧提交标记顺序写入。没有槽或发现撕裂帧时，选择物理下一扇区，必要时擦除并写新头，复制最多 K−1 条历史记录、写新记录，最后发布新扇区。旧扇区在整个切换阶段保持有效。程序收到返回确认后，后续重启必须包含新窗口。相同事件再次提交会获得新的序号。
4. 负对照只改变新头发布标记的位置，提前到复制和写入之前。独立的应用层判据仅用输入 events、追加序号和 K 截取允许窗口，不解析介质、不读取实现返回的序号。每行从切断后的字节重新挂载。

切点 0 是本次追加开始。此后每完成一个物理字节递增 1，即使某次编程字节已经等于目标值。最后一行再增 1 表示应用收到成功返回。prefix_bytes 为当前物理调用内的前缀长度，address 为该调用的起始字节地址。连续调用的交界处记录一次。每次追加的起点是此前所有追加均已确认的镜像。窗口从全体已确认事件历史截取，覆盖淘汰事件的时机由 K 决定，物理旧扇区中的残留字节不会扩大应用窗口。

## 实测阶段与边界

- V0（2026-12-01）。[探针](probe.py) 针对两个满帧槽的情况，重放首次回绕时擦写目标扇区的全过程。正确策略在 184 个字节切点中全部符合承诺，提前发布策略有 72 个失败。[现场输出](evidence/v0.txt)
- V1（2026-12-02）。增加可变几何、可复用轨迹输入、完整单切点矩阵、镜像导出和独立进程解码。示例 8 次追加覆盖两次真实的模拟扇区擦除和 256 个擦除字节边界，正确策略与负对照各检查 748 行。八项测试另覆盖 5 种几何、部分编程、UTF-8、不同载荷续写和第二次启动。[摘要](evidence/commit-last.json) · [负对照摘要](evidence/publish-first.json) · [测试](evidence/tests.txt)

实验中每次调用阻塞、依序完成。它只穷举给定轨迹和规定的字节前缀。任意位子集撕裂、写入重排、坏块、读扰、磨损和硬件时间特性均需其他实验。CRC 在这里用于识别帧与头的完整性，未模拟独立随机位翻转和 CRC 碰撞。发生“提交已落盘但未收到 ACK”时，上层要自行决定是否对重复语义事件去重。V1 枚举单切点，包含针对首次回绕的重启续写测试。尚可系统比较第二次追加也再次断电时的恢复。

代码、样例与输出均为项目原创，未复制参考实现。运行依赖为 Python 标准库（CPython 使用 PSF License 2.0，zlib 采用 zlib 许可），无需第三方包或联网。

### V2 · 镜像导出时的输入保护

独立审查复现了一个文件身份问题。如果输入轨迹与输出镜像是同一 inode 的两个硬链接，V1 会用镜像数据覆盖轨迹。V2 通过文件身份识别已有输出，拒绝主路径、符号链接与硬链接别名。CSV 和镜像都先写入目标目录中的临时文件，再原子替换目标。新增回归覆盖旧轨迹、硬链接和无效切点下旧镜像的保留。在 CPython 3.12.14 上 9 项测试通过，两个 CSV 与失败镜像仍逐字节匹配 V1。[独立审查](reviews/independent.md) · [V2 测试](evidence/v2-tests.txt)

### V3 · 重启后再断一次电

单次断电试验中，提前发布策略首次在第 4 次追加失败。二次断电试验把首次违例提前到第 2 次追加。第 2 次追加的首字节已经写入时断电，序号 1 完整，下一帧槽有残留。重启后写入独立的新事件时，日志必须提前换扇区。在新扇区头发布完成、旧记录还没复制的第 20 个切点再次断电，恢复得到空窗口，丢失了已经确认的序号 1。

```sh
python doublecuts.py sweep examples/oven.json --next "after reboot" --output /tmp/flash-double-good.csv.gz
python doublecuts.py sweep examples/oven.json --next "after reboot" --adapter publish-first --output /tmp/flash-double-bad.csv.gz
python doublecuts.py replay examples/oven.json --next "after reboot" --adapter publish-first --append 2 --first-cut 1 --second-cut 20 --image /tmp/flash-double.bin
python ledger.py recover examples/oven.json /tmp/flash-double.bin
```

先对每次追加的所有第一切点按 V1 判据验证。只有恢复窗口等于应用认可的“之前”或“之后”之一时，才启动第二次追加。应用先读取完整窗口，把已落盘但尚未返回的事件纳入已知历史，接着追加 `--next`。这个新事件可以与第一次尝试的载荷不同。第二次判据由原始事件序列、第一次匹配的前缀长度和新载荷构造。每个有效第一状态再次枚举所有顺序字节切点及第二次 ACK，比较整个窗口中的序号和值。

| 策略 | 第一切点 | 第一切点已有违例 | 有效且不同的第一镜像（按追加分组） | 第二切点 | 第二切点违例 |
|---|---:|---:|---:|---:|---:|
| commit-last | 748 | 0 | 598 | 121,564 | 0 |
| publish-first | 748 | 216 | 434 | 81,552 | 26,136 |

每次首次追加内部，字节完全相同且通过第一判据的恢复镜像只展开一次。等价切点数为 equivalent_first_cuts，每个分组的最早切点为 first_cut。不同首次追加单独计数。第一步已经失败的 216 个切点没有可接受的恢复基线，在第二步统计之外。这些行数是确定性枚举结果，不能直接解释为故障概率。可用 sweep 的 `--append N` 单独比较某一次首次追加，或用 replay 的两个切点参数还原逐字节结果。

[正确策略逐行 CSV.gz](evidence/v3-good.csv.gz) · [负对照逐行 CSV.gz](evidence/v3-bad.csv.gz) · [正确摘要](evidence/v3-good.json) · [负对照摘要](evidence/v3-bad.json) · [二次断电回放](evidence/v3-replay.json) · [裸镜像](evidence/v3-cut.bin) · [解码结果](evidence/v3-remount.json) · [12 项测试](evidence/v3-tests.txt)

V3 的矩阵覆盖本例全部 8 次首次追加、一个固定的新事件和第二次断电。任意长度的连续重启链与设备实测需要独立验证。

## 独立复验

[首次独立评审](reviews/independent.md) · [最终复验](reviews/final.md)
