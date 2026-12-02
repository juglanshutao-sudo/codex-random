# 沙落成章独立产品与作品评审

任务 `20261201-8c7d55fa-P14`，版本 1.1.0，冻结提交 `a9443621fd3c5734c7e2caa4ef7ed5f3293b4fb1`，项目树 `c54642aa788828206e7d3566cee22aa14b4e3224`。审查者 `/root/systems_review`，2026-12-02 UTC。由 `git archive <冻结提交>:projects/avalanche-score--8c7d55fa--p14` 取独立副本。Linux x86_64、Python 3.12.14、NumPy 2.3.5、FFmpeg／FFplay 7.1.5。

## 实际复演、播放和失败路径

以下命令在导出目录运行。

```sh
python -B -m unittest -v tests
python -B verify.py
python -B compare.py
python -B perform.py render --out trial
python -B perform.py replay edition/ledger.json trial/from-ledger.wav
cmp trial/album.wav trial/from-ledger.wav
cmp trial/ledger.json edition/ledger.json
cmp trial/atlas.svg edition/atlas.svg
python -B perform.py trace II.05.02 --solo trial/reed-note.wav > trial/trace.json
cmp trial/trace.json evidence/trace-II.05.02.json
python -B perform.py trace II.00.00
SDL_AUDIODRIVER=disk SDL_DISKAUDIOFILE=review-playback.pcm ffplay -v warning -nostats -nodisp -autoexit edition/album.flac
python -B check_player.py review-playback.pcm
```

八项测试通过，全部 cmp 相同；不存在的波次退出 2 并打印 unknown wave ID。ffprobe 给出 66.376463 秒、22,050 Hz、16 位双声道。独立用 Python wave 读取从原谱生成的 PCM，逐字节等于 ffmpeg 解码 FLAC 的 5,854,404 字节，SHA-256 为 `ee2cc84318bb1512146069ecd56fb181eaeed5009ffc4cfe23409a4dadd228f3`。另用自制乐谱删空第二幕 drops，render 成功。保留首幕尾音衰减时间后，第二幕剩余区段所有样本为零。

## 单波与整曲可辨的结构

从 II.05.02 追到第五投 (5,4) 加 11 粒，次波格号 26、33、40 对应 (5,3)、(5,4)、(5,5)。质量在该波前后皆为 107，账本只有一条簧音记录。第 534025 帧对应 24.218821 秒。独奏 WAV 有 44,100 帧；用 NumPy 对右声道做 FFT 测得主峰 311 Hz，与 MIDI 63 的 E♭4 一致。对起音前 70 毫秒取均方根，右／左之比 2.434，与该事件向右的声像吻合。独奏独立归一化，不能用来代表这一声部在混音中的绝对响度。

先看出版 PNG，再看原谱。三行对应三幕，中间的蓝色音群明显密于上下两行，末幕灰绿群向低音区下行。右侧方阵使用各幕独立色阶，图例能解释圆点、空心环、点径与短线。图上没有逐秒刻度，精确找单波需借助 trace。逐个核对 SVG 654 个圆，相应账本中散失的 362 波均为空心。每秒波数依次为 5.667、23.073、3.792；第二幕电平均方根 −14.58 dBFS 高于两侧。图谱的疏密和播放数据体现同一分段编排。

## 物理、创作来源与适用范围

我另用 Python 逐格找出全部高度至少 4 的格，冻结该集合后才向四邻分配，独立重算 53 投、654 波，逐波核对格号、损失，再核对每投终态稳定。初始 113＋投入 614－边界流失 630＝终盘 97。原版同时翻转床面与投粒后，654 波守恒关系不变，左右声道互换的逐样本最大差为 0；改变种子则有 50/53 投改变波数。同步轮次是作品选取的音乐时钟；速度、三种音色、音阶与投粒安排由作者创作。有限二维开边界格点的模型足以重演账本，结论限于这个模型。参考文献中关于汇与稳定化的定义能在原文找到。[SageMath 沙堆模型](https://doc.sagemath.org/html/en/thematic_tutorials/sandpile.html) · [Reich 演奏说明](https://www.kim-cohen.com/Assets/CourseAssets/Texts/Reich_Pendulum%20Music.pdf) · [Csound 等功率声像](https://csound.com/docs/manual/pan2.html)

**通过。** FFplay 从开头播放到自然退出，SDL 设备捕获 5,853,184 字节。本次设备没有添加前导帧，首个非静音帧为 1，最后一个为 1,436,707，两者之间与发行文件解码逐字节一致，内有 1,369,939 个非零帧。设备端对末尾数字静音的分块长度与 FLAC 可不同，全轨长度已另以解码核定。当前环境没有 /dev/snd；以上是实际播放器输出、声道测量与图谱审看，没有实体扬声器、耳机或听众主观评价。项目达到所登记的播放、复演与可追踪要求，无阻断项。
