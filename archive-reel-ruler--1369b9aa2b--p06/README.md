# 胶片卷尺 · Archive Reel Ruler

影像档案接收时，一只写着「400 英尺」的卷盘可能只绕了一半。编目员量取**片包外缘到外缘的直径**和实际卷芯外径，填入有效层厚的可接受范围，就能生成片长区间。放映速度有几种解释时，同一卷在清单中逐个列出情景。

## 从一卷开始

需要 Python 3.9 或更高版本，仅使用标准库。在项目目录运行：

```sh
python3 ruler.py examples/bench.csv
python3 ruler.py examples/bench.csv -o catalog.csv
python3 -m unittest -v
```

复制 [测量底稿](examples/bench.csv)，保留表头，每卷填一行。输入为 UTF-8 CSV，可有 BOM。带逗号的文字用双引号括起。输出的 [20 列编目表](examples/catalog.csv) 是交接基准。需要在电子表格里查看、排序或交回清单时，请按下节生成文本型工作簿。同一卷有多个速度时，每个速度占一行，清点实体卷应按卷号去重。

|底稿字段|含义|
|---|---|
|reel_id、basis|唯一实物卷号，以及测量者或交接记录、层厚依据、盘上标记和特殊情况。两栏必填。|
|unit|两组直径的共同单位，填 mm 或 in。|
|pack_lo、pack_hi|片包直径下、上限。过芯中心测量；用半径尺时将半径乘二。量胶片外圈，避开盘缘。|
|core_lo、core_hi|芯外径下、上限，取胶片起绕处。两个区间都可填写同一数值表示点估计。|
|pitch_lo_um、pitch_hi_um|有效层厚下、上限，单位固定为微米。含片基、乳剂与卷绕空隙，可用相同库存和绕法的已计长样卷校准。|
|gauge|regular8、super8、16mm、35mm-4perf 对应名义每英尺 80、72、40、16 帧。片规待定填 unknown。|
|fps|选填。单速填 24，多速填 18&#124;24。片规待定时留空。|

例如 UK-7-DEMO 得到 **375.1–424.7 英尺，24 帧/秒时 625–708 秒**。手册记载七英寸满盘约 400 英尺，16 mm 在 24 帧/秒约 11 分钟；这条演示的片包与芯尺寸为假设值。SHOW-15 则复算公开的 15 英寸分体盘容量，按「片包恰好到盘缘」及所列层厚得 2729.1–2729.2 英尺，与原文约 2729 英尺的精度相符。完整出处和数据界限见 [资料核对](REFERENCES.md)。

## 用 LibreOffice Calc 交接清单

保管好生成清单时的测量底稿（如 `bench.csv`）和原清单（如 `catalog.csv`）。经手人收到、打开和交回的是单表 XLSX。下列交接命令支持 Linux，需要 Python 3.9+ 和前台运行的 `soffice`。可用 `SOFFICE` 指定程序路径。自定义启动器须保留传入的文件描述符并等到转换结束。

```sh
python3 calc_handoff.py pack catalog.csv work.xlsx
# 在 Calc 中打开 work.xlsx；可排序整行，保存并交回这张工作簿。
python3 calc_handoff.py receive work.xlsx catalog.csv returned.csv
```

同一台 Linux 机器上，以同一有效用户身份、共享同一本地 `/tmp` 的本工具交接请求会依次使用 Calc。打包的两次转换、获准的缺产物重试和最终发布属于同一次交接。等待上限默认 120 秒；可在子命令前指定秒数，例如 `python3 calc_handoff.py --queue-timeout 10 receive work.xlsx catalog.csv returned.csv`。设为 `0` 表示繁忙时立即退出。排队超时会提示“本次未启动转换”并返回 2，不创建目标文件。此上限只计算等待队列的时间。

队列使用本工具的用户私有目录 `/tmp/archive-reel-ruler-calc-<有效 UID>`。目录在交接结束后保留，锁由内核随最后一个持有描述符的进程关闭而释放，无需手动清理。其他应用及直接运行的 Calc 使用自己的启动方式。[排队、超时与异常释放实测](evidence/fdeep-r3/README.md)

`pack` 让 Calc 按 UTF-8、逗号分隔、双引号定界读取原清单，把 20 列全部指定为文本。它先将生成的 XLSX 试导回 CSV，核对成功才交出工作簿。`receive` 从交回的 XLSX 导出 UTF-8 CSV，调用原校验器重算，并按「卷号、情景速度」与保管的原清单逐字段核对。行或列调换顺序仍可核对。两个输出路径均须是新文件；遇到差异会以状态 2 退出，原清单仍可用于重新交接。确需修订测量数据时，请更新测量底稿并重新生成清单。

要演练整个流程，先运行 `python3 ruler.py examples/calc-bench.csv -o catalog.csv`，然后运行上面两条命令。最后可独立执行 `python3 ruler.py --verify returned.csv --against examples/calc-bench.csv`，应得到「核对通过：5 卷，6 个情景。」这份[合成底稿](examples/calc-bench.csv)含卷号 `000123`、片包直径 `6.40` 和带逗号、双引号的中文备注。用通用格式直接打开 CSV，宿主会将前两项写为 `123` 和 `6.4`。[LibreOffice 正反对照与独立回执](evidence/fdeep-r1/README.md)

如果 Calc 已退出且预期的输出文件没有生成，交接命令会记录进程退出码，以全新的 Calc 配置和输出目录再尝试一次。已产生空文件、进程异常且留下部分输出、工作簿结构错误或字段核对失败时，交接立即结束。可用同一组命令收取与 `catalog.csv` 放在同目录的 `catalog.xlsx`。[同名、并行和原生转换失败的复验](evidence/fdeep-r2/README.md)

## 读清单

米、英尺和秒各有下限和上限。数值由未取整的中间量分别向外取整。秒数按整卷经过片门计，含片头、片尾及空白段。fps 留空时保留长度并将秒数留空。同径点值给出零长度。直径区间有重叠时，所有允许的几何关系里可能有空卷，下限为零。若片包上限小于芯下限，命令报错并指出行号及卷号，既有目标文件仍可使用。

令 D、d 为片包及芯外径（mm），t 为有效层厚（µm），则米数为 π(D−d)(D+d)/(4t)。下限取 D 最小、d 和 t 最大；上限反向取值。以 0.3048 米换一英尺，再乘每英尺帧数除以给定速度得到秒。以上界限以圆形片包及有效层厚处在填写区间为前提。偏心、变形、夹纸、不同片材拼接、收缩和不明原速均会影响实际结果；需要精确内容时长时应记录计长或扫描的结果。

## 可重复验收

```sh
python3 evidence/v0_probe.py
python3 ruler.py examples/error.csv
python3 -m unittest -v
```

错误样例应返回 2，说明片包比卷芯小。V0 的 [16 组逐层圆周求和](evidence/v0.csv) 检查直径与层厚极值。V1 检查公英制等价、单调性、片规、空卷、速率、无效输入和目录替换行为。[迭代记录](ITERATIONS.md) · [测试输出](evidence/v1-tests.txt)。代码、文档及编写的示例按 [MIT 许可](LICENSE) 发布，外部资料归各自权利人。

## 交接时复核

```sh
python3 ruler.py --verify examples/catalog.csv
python3 ruler.py --verify examples/catalog.csv --against examples/bench.csv
```

第一条从清单里携带的测量值和速度列表独立重算，可发现少了一种速度、同卷输入矛盾、重复情景及派生值被改。第二条以交接前保留的原始测量表为基准，也能发现整卷被删，或整卷依据一起被改。两种方式均允许换行排序与移动列，按卷号和情景速度对齐。比较保留的文本及小数位，表格软件改写小数位时也会报告差异。退出码 0 表示通过，2 表示有差异或无效输入。

## 有已计长样卷时校准层厚

从 [已计长样卷底稿](examples/known-reels.csv) 开始。每行写入独立计长的参考卷号、材质及绕法分组、片包与芯直径范围、长度上下限和长度单位（m 或 ft）。source 记录计量卡、仪器或交接来源，scope 写明可转用的库存、收卷方式和限制。厚度边界由计长和两个直径的边界一起决定。

```sh
python3 ruler.py --calibrate examples/known-reels.csv
python3 ruler.py examples/linked-bench.csv --references examples/known-reels.csv -o linked-catalog.csv
python3 ruler.py --verify linked-catalog.csv --against examples/linked-bench.csv --references examples/known-reels.csv
```

[关联卷底稿](examples/linked-bench.csv) 用 reference_id 和 stock_group 替换手填层厚的两列。程序检查分组能否对应，将样卷原始读数、计长单位、依据和适用条件一并写入目标卷的 basis。适用条件的物理核实由现场编目员完成。

教学示例给参考卷 199.5–200.5 ft、片包 118.6–119.2 mm、芯 50.6–51.0 mm。[校准表](examples/calibration.csv) 得到有效层厚 147.344213–150.450565 µm。[接收卷清单](examples/linked-catalog.csv) 应用两端厚度计算出 301.8–315.5 ft，在 24 fps 下为 503–526 秒。这里的计长单和读数均为模拟。输出层厚保留六位小数用于保守传递界限；现场精度由测量跨度决定。

设单位为 mm 的环面积 A = π(D²−d²)/4，样卷长度 L 为 m，层厚（µm）= A/L。其下限用最小外径、最大芯径及最大长度；上限反向。参考卷的最小外径必须大于最大芯径，已知片长下限必须为正。样片的整卷计长应含计入直径的片头及片尾。不同张力、片基或修复拼接的卷须重新判断分组。

[独立 V1 评审](../_lab/batches/20261202-1369b9aa2b/reviews/P06/root-v1.md) · [V3 验收记录](evidence/v3-tests.txt)
