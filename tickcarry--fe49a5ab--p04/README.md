# Tickcarry · 视频帧究竟分到几个音频样本？

48 kHz 音频配 30000/1001 fps 视频，每帧平均有 1601.6 个样本。把 300 帧逐帧取整会多写 120 个样本，合计 2.5 ms。相同 300 帧按五帧一包，每包重新计数恰好对齐；按一帧一包，同一策略会重现全部偏差。本实验可以逐帧重现这个差异，还可以检查剪辑是否各自拥有独立时间原点。

## 运行

在本目录运行，使用 Python 3.10+ 标准库。验证环境为 CPython 3.12.14、Linux。所有输入均为本地文件。

```sh
python3 tickcarry.py trace examples/edit.csv
python3 tickcarry.py trace examples/edit.csv --rate 48000 --policy clip_reset --clock independent
python3 tickcarry.py trace examples/trim.csv --policy clip_reset --clock independent
python3 tickcarry.py study > /tmp/tickcarry-study.csv
cmp /tmp/tickcarry-study.csv evidence/study.csv
python3 -B -m unittest -v
```

输入 CSV 表头为 `clip,frames,fps`。一行代表一个包，帧数为正整数，帧率使用正有理数，可写为 `30000/1001`。连续同名的 clip 属于同一片段；名称发生变化即开启新片段。可选第四列 `source_in` 指定源入点，单位为非负的有理秒数。有值即重新开启片段，允许从同一素材连续切入两次；为空即沿用现有片段，名称变化时默认源入点为零。采样率是整条计划统一的正整数 Hz。

| 策略 | 分配起点 |
|---|---|
| frame_round | 每帧独立取整 |
| packet_reset | 每包开始 |
| carry | 整条输出开始 |
| clip_reset | 新片段开始，按源入点初始化相位 |

`continuous` 以整条输出起点为原点，`independent` 在前一段的 oracle 终点接入下一段，并保留其源入点的取整相位。分配策略与评价时钟可独立指定，同一段输入的正确答案取决于素材的时间契约。

## 怎么读结果

`trace` 的每行包含分配给该帧的样本数 samples、该帧结束的累计样本号 end、由绝对时长一次取整获得的 oracle、两者有符号差 grid_error。phase_error 是 end 减当前时钟上的理想有理位置，width_error 是该帧分配量减理想时长，单位均为样本。`packet_end=1` 表示包末。`study` 输出所有实验条件的终点误差 end_error、最大绝对整数网格偏差 peak_grid、最大绝对相位误差 peak_phase、最大绝对单帧时长误差 peak_width、最大绝对包末相位误差 peak_cut、偏离 oracle 的包末个数 offgrid_cuts。CSV 中的分数都是精确值。

## 同一个半帧从哪里剪入

48 kHz 下，用 96000 fps 构造每帧恰好为半个样本的检验。设 Q(x)=floor(x+1/2)，源入点为 s 个样本，一段时长 d 在源网格上占据 Q(s+d)−Q(s) 个样本。从 s=0 开始半个样本分到 1，从 s=1/2 开始同样时长分到 0。示例将两段顺序接合，又在第二段内分包，独立片段策略依次分配 1、0、1；输出终点是 2，三个边界的 grid_error 均为 0。将 `--policy` 切换为 `packet_reset` 可看到每包重新从零取整的后果。[输入](examples/trim.csv) · [完整输出](evidence/trim.csv)

源入点只影响 clip_reset 分配和 independent 参照。独立时钟以样本位置 s 为源原点时，phase_error 按“当前累计输出 −（上一片段的 oracle 累计终点 + s + 当前片段耗时 − Q(s)）”计算，其中耗时已换算为样本；这保留了源端的边界量化误差。

## 研究结果

研究标签为**在声明范围内获得支持**。336 个条件覆盖两种采样率、20 个等帧率/分包组合、1 个混合帧率编辑计划、两套时钟和四种策略。连续保留余数在全部连续时钟案例的 peak_grid 都是 0。独立剪辑混合帧率案例中，48 kHz 连续保留的终点比独立时钟少 1 个样本；新剪辑重置在该案例各边界均匹配独立 oracle。CSV 可筛选查看全部条件，包括策略相同的情形。[完整实验表](evidence/study.csv) · [五帧逐样本示例](evidence/demo.csv)

若理想增量是有理数 d，第 k 步先把 d 加入余额，发放整数部分，余数保留至下一步。从零起算时初值是 1/2，所以累计发放量恰为 floor(1/2 + 已累计的理想时长)。把各步除法等式求和即可消掉中间余数。每个连续起点内的相位误差落在 (-1/2, 1/2]。重分包没有改变加数顺序，对只在时间原点重置的策略无影响。重置一个非零的真实相位会改变后续样本选择，例子见 [V0 探针](evidence/v0.txt)。

此处只分配样本数与边界，没有读取音轨、播放同步测量或测量硬件漂移。输入为固定采样率、包内固定帧率的合成计划。可选源入点支持对正向播放素材的精确裁剪。[立项、假设与三项参照](docs/design.md) · [迭代](docs/iterations.md)
