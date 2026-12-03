# P11 独立实演评审 · 轴上的黎明

评审者为 Codex 任务 `/root/mediaengine`。冻结提交 `5b35ce72acbd`，独立副本的 23 个文件与 Git 树的 blob 逐一相符。实测 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、FFmpeg 7.1.5。原版三章和可编辑总谱达到数字声音作品的交付条件。改谱失败会损坏已有演出版本，须修正后复验。

## 从听众席到编谱桌

从项目目录用 `SDL_AUDIODRIVER=dummy ffplay -nodisp -autoexit -hide_banner -nostats performance/dawn.wav` 连续播放全曲，并分别由同一播放器播完三首 chapter 文件。四个进程全部正常终止。以 Python 标准库 wave 解码，再用 NumPy 分章、分轨和频域复查。把 SVG 以 PyMuPDF 栅格化后实际看图，能顺时针读出外圈在 180° 的空位，右栏可沿同一横轴追三个入声时刻。此环境没有 `/dev/snd`，会话音频输入也不支持回听；播放器按时钟运行到终点，以下体验判断来自谱面和声音信号读数。人耳感到的方位、风噪质感及亮部音量不能据此定案。

| 谱面时段 | 从交付录音读取的事件 |
| --- | --- |
| 0–12 秒，缆绳松了 | 前 2 秒龙骨、缆绳、尾流的 PCM RMS 为 1061、0、0。3.2–5.5 秒变为 1165、835、0，6.4–7 秒三轨均有声。先独奏后轮流加入，符合第一行排练提示。 |
| 12–22 秒，水面提起 | 从 14–16 秒左右两条指定分轨取 Hann 窗频谱。龙骨的第一强系列为 160、320、480 Hz，缆绳为 240、480、720 Hz。同轴具体造成 3∶2 音程，20 转/秒平台与谱图相合。 |
| 22–34 秒，把风还给水 | 31–32 秒为 969、0、881；33.2–33.8 秒为 526、0、0。中央先退，随后尾流消失，留龙骨收尾。停转使首章的空间层次以反向退出再现。 |

独立按谱中三组 pan，以 `cos((pan+1)π/4)`、`sin((pan+1)π/4)` 加权整型分轨，舍入后逐样本还原母带。母带为 24 kHz、816000 帧、双通道。三章各 288000、240000、288000 帧，拼接亦完全相等。重跑 `python -B siren.py score.json --out recovered`，八个输出与发行版逐字节一致。

分别运行 `python -B variation.py score.json filled.json --restore-wake` 和 `python -B variation.py score.json fast.json --speed-factor 1.25`，再渲染两次。补回 180° 的第十六孔后，31–32 秒尾流 RMS 从 881 变 940，另两轨同时段仍为 969、0；图上多一槽。加速谱在 14–16 秒生成 200 和 300 Hz 两个基音。两版分章和分轨各自都能无损还原自己的母带。把尾流第一孔中心移到 22.4°，邻孔为 22.5°，渲染明确报告 wake 孔位重叠，未建立目标目录；改回好谱后用同一目标成功。

## 必须修复的旧版覆盖

在临时目录把 `performance` 复制为 `previous`，从上述 fast.json 删除 subtitle 并保存为 missingfast.json，再执行 `python -B siren.py missingfast.json --out previous`。命令退出 2，报缺少 subtitle，但 `diff -rq previous performance` 显示七个 WAV 全部已被新版替换；两份 plate.svg 仍逐字节一致。观众会拿旧盘图听快四分之一的演奏。在全新目标上同一错误留下七个 WAV 和一个缺总谱的目录。重跑成功文件只修复这一次输入，不能挽回已覆盖的旧录音。

复验条件为缺少谱面字段及制品写入失败时，已有好版本全目录摘要相同，新目标不出现半套制品；更正后一次交付同版母带、分轨、三章和 SVG。现有三章回读以及两种变奏应继续通过。

## 三个器物参照

- Smithsonian 演示盘说明每秒圈数乘每圈孔数给出音高，馆藏还区分气压驱动转动和独立手摇。此作的转速与三个风门可分别编写，160/240 Hz 实测复现前一关系；实体空气回馈仍在数字模型范围之外。[Smithsonian · The Acoustic Siren](https://amhistory.si.edu/science/sirens.htm)
- Iowa 的 Seebeck 教学步骤让人将气流对准不同孔列听音高变化。这里保留同一时间原点的三条分轨，听众可独立播放，编谱者可直接补单孔。真实喷嘴的位置与手势需要另行测量。[Iowa · Seebeck Siren](https://instructional-resources.physics.uiowa.edu/3c2030-siren-disk-seebeck-siren)
- Toronto 双笛说明多组孔可同时形成和弦。作品把同时发生的关系嵌入先后进入的三章，各圈最终可从母带分解核对。其历史器物的声学辐射与现场响度没有在此复现。[University of Toronto · Double Siren](https://utsic.utoronto.ca/wpm_instrument/double-siren/)
