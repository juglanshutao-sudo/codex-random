# 发行记录 · 1.1.0

2026-12-02，Linux x86_64，CPython 3.12.14，NumPy 2.3.5，FFmpeg／FFplay 7.1.5。本目录包含作者实测，独立评审由批次协调者另行记录。

| 阶段 | 问题、操作与观察 |
|---|---|
| V0 | 先写四个物理测试，初跑因求解模块尚未实现而失败。实现同步求解后通过黄金例与 1,024 个串行对照。反例：单格初值 3 是静止的，加 1 粒后四粒全入汇；中心堆有 8 粒要分两波释放，同一波不能把一格倒两次。2×2 沙盘同一行的相邻两格同时到 4 时，同步一次与串行两次能到达同一终态，记录的节奏不同。 |
| V1 | 手写 53 个投粒指令，贯穿三次速度／音色转换。完成音频渲染、可重放账单、视觉谱和 CUE。完整运行 render → replay → cmp，原谱生成的 WAV 与发行账单单独生成的 WAV 一致。Inkscape 光栅化出版谱后实际打开 PNG，三幕的簇群、末幕下行、格点密度图及图例可辨。 |
| V2 | 作者冻结候审。此处没有独立评审结论。 |
| V3 | 为难以拆听的中央密集声部加入单波试听；为声像的物理含义加入完整镜像演奏。比较种子只变一位、左右翻转和原版，保存每一投波数与整轨样本之差。添加全休止反例、非法坐标／质量保护、外部解码与逐波重建。用 FFplay SDL 磁盘后端检验播放实际送出的帧。 |

### 复跑命令与结果

在项目目录中执行下列命令。快速核验实测约 3 秒；全程播放需要约 67 秒。生成文件在 build 中，可删除后重建。

```sh
python -m unittest -v tests
python perform.py render --out build
python perform.py replay edition/ledger.json build/from-ledger.wav
cmp build/album.wav build/from-ledger.wav
python perform.py trace II.05.02 --solo build/one.wav
python verify.py
python compare.py
SDL_AUDIODRIVER=disk SDL_DISKAUDIOFILE=build/player.raw ffplay -hide_banner -nostats -nodisp -autoexit edition/album.flac
python check_player.py build/player.raw
```

- [八项测试原始输出](tests.txt)。穷举覆盖所有 2×2 的稳定床面，分别在四个位置加 6 粒；大网格仅覆盖给定演奏和所列反例。
- [逐波核查与解码结果](verification.json)。1,463,601 个双声道帧；绝对峰值 29,163，满刻度 32,767。数字电平、发音率、倾倒和散失量按幕给出。保留两秒全曲释放时间，表中幕长从乐谱速度计算。
- [镜像／种子对照](counterfactual.json)。原作与左右互换演奏逐样本对换后误差为零。换种子时，仅首三投波数就从 1、1、18 变为 5、16、8；两例共用同一音阶、振荡器和投粒表。
- [FFplay 输出](playback.txt)与[设备帧比较](player-frames.json)。SDL 设备在开头加 4,096 字节缓冲，首个非零至最后一个非零帧均与发行 FLAC 解码逐字节一致。播放器可填入或截去末尾的数字静音；FLAC 的全长度由 verify.py 另外验过。设备端没有物理扬声器，数据不涉及人工听评和房间声学。
- [代表事件原始输出](trace-II.05.02.json)。错误命令 `python perform.py trace II.00.00` 则以码 2 退出并指出未知 ID。

发行时用 `ffmpeg -v error -i build/album.wav -compression_level 8 -metadata title=沙落成章 -metadata artist="Avalanche Score" edition/album.flac` 编码。图谱 PNG 可用 `inkscape edition/atlas.svg --export-type=png --export-filename=edition/atlas.png` 生成。编码器版本和字体影响文件字节，核验程序直接检查无损 PCM 和 SVG 源。
