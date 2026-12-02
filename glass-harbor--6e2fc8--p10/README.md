# 玻璃港三景 · Glass Harbor

一张 1 分 57 秒的原创电子室内乐 EP。三名虚拟擦杯乐手坐在一条渡船的船尾、栏杆旁和信号灯下。贯穿三景的是 A–C–B 三个干杯音，第一个音像在等回声，第二个音向上探，第三个音往回收一级。每次落指的水位会把这三个音略微拉低。

| 曲目 | 时长 | 聆听线索 |
| --- | ---: | --- |
| [01 · 探水 / Soundings](release/01-soundings.wav) | 0:38 | 左侧低杯先响。右侧在 2.25、5.15、8.05 秒分三次试水，栏杆边的声部接过相同音形。 |
| [02 · 链渡 / Chain Ferry](release/02-chain-ferry.wav) | 0:39 | 三下短抓、两下应答。来回穿过声场的短音到 20 秒左右被三个长音暂时拦住，26 秒重新启动。 |
| [03 · 余像 / Afterimage](release/03-afterimage.wav) | 0:40 | 到 26 秒，两侧乐手取同名的杯。先相差 16 音分，随后只差 2 音分，中心低音慢慢留在原处。 |

**一分钟试听。** 打开第二景，听开头的五次落指，再跳到 20 秒听三声部合流。随后听第三景 26–36 秒的双人排练，留意两侧延音相合时脉动的速度。全辑按表中顺序连续播放即可。[外侧双人排练 WAV](rehearsal/outer-pair.wav) · [三页演奏谱 PDF](release/parts.pdf) · [逐次落指的实音与时刻](release/event-sheet.csv)

![第二景的双系统时间谱，上、中、下分别是灯、栏杆、船尾声部](evidence/chain-ferry-score.png)

## 改一次水位，再印一份录音

播放器可直接打开三个 24 kHz、16 位双声道 PCM WAV。重新创作使用 Python 3.12、NumPy 与 ReportLab。Linux 上测试。下面的命令均从本目录运行，输出放在独立目录。

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
cp score.csv my-score.csv
python render.py --score my-score.csv --out my-release
```

在 `my-score.csv` 找到事件 `s02`，把 `water` 的 0.53 改为 0.90，保持同一只 A4 干杯，再执行最后一条命令。逐行比较两份 `event-sheet.csv` 中的 `hz`，即可听到并读到音高变化。三个 WAV、一份实音表和谱页一起更新。[可编辑手势谱](score.csv) · [座位、曲序和空间设置](album.json)

| 参数 | 单位与作用 |
| --- | --- |
| `scene`、`id`、`voice` | 场景键、全谱唯一事件键、声部。固定事件键保留该次落指的随机纹理。 |
| `start_s`、`hold_s` | 进入时间和持续接触的秒数。抬手后尾音可与下一次擦奏交叠。同一乐手同时只碰一只杯。 |
| `dry_note` | 未加水时的音名，A4 = 440 Hz，支持 C2–B6 及升号。每个声部代表拥有一组杯的乐手。 |
| `water`、`pressure` | 相对水位 0–1、力度 0.05–1。杯中水增多时基频下移，高模态变暗。 |
| `gesture`、`detune_cents` | `circle` 缓慢起振，`brush` 轻擦，`catch` 快速咬住杯沿。单次调整音高 ±60 音分。 |

`album.json` 的 `pan` 按左 −1、右 +1 等功率定位，`brightness` 控制高模态，`room` 控制短反射。支持 1–12 景，每景 2–180 秒。每景的时间谱分两行连续读，横线长度给接触时间，粗细给力度。圆头、斜线和方头分别给三种擦奏。最终实音及精确水位见事件表。

## 排练与混音

```bash
python rehearse.py 03-afterimage --from 26 --to 36 --voices keel,lamp --out my-duet.wav
python rehearse.py 03-afterimage --from 26 --to 36 --voices rail --out my-rail.wav
```

单独印出指定声部的任意 0.05 秒以上乐段。保留原曲的声像、音量、空间反射及切点之前已起振的尾音；两端各有最多 12 毫秒淡入淡出。各个声部采用整景母带的增益，可按相同区间分别导出后相加。排练输出使用新的 WAV 文件名。

正式发行目录由 `release-manifest.json` 记录所管理文件的 SHA-256。重印会清除上一轮已删除场景的 WAV，同目录的其他文件原样保留。手动修改的同名文件发生冲突时会报出路径。整套输出先在同文件系统暂存，发布失败会回滚，进程被中止后下次渲染恢复。Linux 目录锁协调并行渲染；外部播放器若正在发布的极短窗口打开不同文件，可能读到相邻两版。恢复支持进程退出情形，未验证突然断电。

## 写作与声响

第一景先给出三音署名，直到低声部再次落到 D，三人方才同时在场。第二景把连线断成落指，3+2 的动作把上一景的静止间隔变成节奏。最后一景把同一杯音分给两侧，用相近频率的拍频代替节拍器。在中间声部之外单听最后一对，是这份排练谱留给听众的第四种距离。

合成器以归一化水位控制基频，并改变三条非整数高模态的相对幅度和频率。四条模态有不同的放手衰减。短暂降音向稳定振动靠拢，带形噪声随手在杯沿的周回起伏。所有音符、声像和纹理均由本项目的乐谱与程序生成。水位曲线、模态比和衰减系数取自作曲调音，未对真实杯形或液体体积做标定。

## 参照、来源与权利

下列资料均于 2026-12-01 在线查阅。展示页、馆藏图与录音均未作为素材复制。

| 参照及访问方式 | 用到的特征 | 这张唱片的处理与差距 |
| --- | --- | --- |
| [富兰克林学会馆藏说明](https://fi.edu/en/science-and-education/collection/benjamin-franklins-glass-armonica)，公开藏品页 | 踏板带动嵌套的定音玻璃碗，湿指可同时演奏和声。 | 将和声拆给三个固定座位上的乐手，采用每次可换干杯及水位的虚拟杯组；没有实现机械转轴。 |
| [Chen 等，American Journal of Physics](https://scholars.lib.ntu.edu.tw/entities/publication/70b255ef-216a-46db-a3e3-f5f9a3562a82)，公开摘要 | 液体降低擦杯基频；简单的附加质量解释存在局限。 | 采用单调水位曲线使谱面参数可听可测。公式系数与真实杯的预测误差未经实验评估。 |
| [Csound 7 的 mode](https://csound.com/manual/opcodes/mode/)，官方手册与示例代码 | 独立模态可按共振频率及品质因数叠加，示例区分激励与共振。 | 将擦、抓、绕三种接触写成可单独排练的手势，各模态独立衰减。使用独立振荡器及包络，没有求解手指与杯壁的反馈。 |
| [英国皇家研究所擦杯活动](https://www.rigb.org/learning/activities-and-resources/singing-wine-glasses)，公开教学页 | 同一套杯可以通过调整水量探索音高并演奏旋律。 | 保留“只改水位再听一次”的可重复实验；实物触感、湿度和杯壁测量留给真实演奏。 |

本项目的乐曲、CSV 乐谱、演奏谱与录音以 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 提供，署名「玻璃港三景 / Glass Harbor」。Python 源码使用 [MIT 许可证](LICENSE)。曲中无外部采样。NumPy 和 ReportLab 依其各自许可证分发。

## 验证与版本

```bash
python probe.py
python verify.py
python verify_publish.py
python verify_rehearsal.py
```

验证覆盖可重现母带、独立频谱、声像、触键差异、谱页、增删曲目与故障恢复。三轨均用 FFplay 实时回放到 SDL 磁盘设备并对照 PCM，三个谱页均经 PDF 栅格化目视核对。此环境没有可用扬声器或模型音频输入，未形成主观听评。[版本与审查记录](evidence/iterations.md) · [录音测量](evidence/playback.txt)

目录 `glass-harbor--6e2fc8--p10`，批次 `20261201-atlas-6e2fc8`，负责人 `/root/p10`。
