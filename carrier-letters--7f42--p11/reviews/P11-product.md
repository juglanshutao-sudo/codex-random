# P11 · 楼有一张嘴独立作品复核

**演出文件、重建、字幕及实际播放器回放通过。初审需修订一处公开的乐谱参数。** 默认作品能从源文件重演。文档承诺的 4–72 个声码器频带中，上端九个整数全部存在空滤波器，设为 72 后整首无法导出。

独立任务 `/root/review_workflows/P11-product`，冻结修订 `8bfcb9f7a086da176aaec8a9b175b1a1d5e259fb`。Linux x86_64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、FFmpeg/FFplay 7.1.5。所有重演、参数变更及证据文件由私有副本 `/tmp/reviewer-workflows-8b/` 产生。

## 看成片与实际回放

- 先于文档与源代码，用 FFmpeg 从分发的 captioned.mp4 每隔十秒抽一帧。两行中英文字集中于底部，与上方动态波形有足够间隔。仅根据画面中的旁白就可恢复“黄铜九字旁的纸条→沿街的水→卡进格栅的纸和最后一口气”这条物件路线。从重复标注的角色名容易判断说话者。抽样画面用同一波形版式表现三处空间，建筑形态靠诗句与声音暗示。12 句中，纸背、小手套、捏合手指和扶手的呼应让同一物件能横贯三幕。
- 全程用 FFplay 回放实际 captioned.mp4 与 comparison.flac，均返回 0，SDL disk 设备写出实际 PCM。另对重建母带运行下列验收，用盘设备保存完整立体声输出。1,127,850 帧（46.99375 秒）、4,511,400 字节按顺序逐字节匹配，双声道差的 RMS 为 0.034709、峰值 0.839996。设备输出 PCM 摘要为 `ce3a1f3207f4a27a006384724fe8370e3eb6556ef9fd02b1f2ff25cd2ce9c60d`。评审接口明确不支持输入音频，没有通过人耳或扬声器独立确认听感、末句辨词率或三种材料的主观辨识度。
- 时间表和容器章节在 0、16.017、31.865 秒切幕。实读 18 条主字幕和 9 条干声、载波、湿声对照标记。每幕第一个句子的干湿包络相关系数分别为 0.981、0.960、0.964，同时干湿原波形的绝对相关小于 0.037。对两处换幕的 80 ms 窗，重跑得直剪 −63.583/−64.059 dBFS、接力 −30.999/−34.280 dBFS。此测量表明交接处的音频发生变化，辨认三下敲击的听众比例未知。

## 重演、对照与问题

- 在私有副本按下列命令渲染并重开。六个输出逐字节等于分发件，MP4 的 H.264 960×400 画面和双声道 24 kHz AAC 可解码。两条 FLAC、字幕及时间表也随作品交付。检查了逐句干湿编排、局部延时、声像、种子载波、短时傅里叶变换、字幕烧录及跨章节转场的实现。`probe.py` 对首句重算得到 8、20、32 带谱形误差为 8.251、5.729、4.665 dB。运行 `openssl pkeyutl` 校验作者提供的播放记录，签名通过。签名只用于核对作者留存的文件，以上结论来自本次重新导出与解码。[FFmpeg flite、showwaves 与字幕滤镜](https://ffmpeg.org/ffmpeg-filters.html) · [SciPy 的短时傅里叶分析](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.ShortTimeFFT.html)
- **中，可复现的合法参数导出失败。** 在私有副本只改 `score/letters.json` 中 `scenes[0].bands` 从 32 为 72，再运行 `OPENBLAS_NUM_THREADS=1 python render.py --out /tmp/letters72-new`。进程返回 1；计算 `desired`、`reference` 时发生无效除法，最终报 `ValueError: cannot encode non-finite audio samples`。逐一枚举 4 到 72：64–72 的第二个 ERB 三角带没有任何采样 FFT 格点，权重和为零，默认值 32 正常。建议为高密度频带选择有样点的构造，或限制可用整数范围并在分析前给出参数诊断。同时对全部声明支持的档位做有限值测试，并在上界实际导出。改回 32 的正式作品已验证可以完整重建。

```sh
D=$(mktemp -d)
OPENBLAS_NUM_THREADS=1 python probe.py
OPENBLAS_NUM_THREADS=1 python render.py --out "$D/rebuild"
OPENBLAS_NUM_THREADS=1 python verify.py --release "$D/rebuild" --playback --save "$D/played.json"
diff -rq release "$D/rebuild"
OPENBLAS_NUM_THREADS=1 python compare_joins.py
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=disk SDL_DISKAUDIOFILE="$D/film.pcm" ffplay -nostats -autoexit release/captioned.mp4
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=disk SDL_DISKAUDIOFILE="$D/comparison.pcm" ffplay -nostats -nodisp -autoexit release/comparison.flac
```

## 修订复验与签署

修订 `9f7aaa2ac31b1e60b07c85dc5202d529e83c0e9e` 在新私有副本 `/tmp/reviewer-workflows-p11-r2/` 验证。再次只将第一幕的频带从 32 改成 72，和初审采用相同真实导出入口。此次六文件全部生成，经播放器格式与字幕验收，46.99375 秒、18 条主字幕、9 条对照，母带摘要 `5570b550f7461fe2d82da19804802ca97513b3da60c69fb8797edd10fe498105`。对独立随机语音替代信号及载波逐一运行 4–72 全部 69 档，输出长度正确、有限且非零，每个滤波器有正权重，分配到每个 FFT 格点的总权重与 1 的差最大为 2.67 × 10⁻¹⁵。3、73、4.5 和空值均给出参数诊断。`check_bands.py --renders` 也顺利重建全稿三种设置（32、64、72）。

正式 32 带作品重新导出的六件文件逐字节匹配修订版发布包，且与初审同名文件一致。对修订版重新生成的母带再做一次完整 FFplay 设备回放，4,511,400 个原始 PCM 字节全部匹配。另对独听带三段原载波测量，主峰分别约 82、1,160 和 141 Hz，RMS 分别为 0.0845、0.0847 和 0.0847，三种材料在相近电平下有不同频谱。

**最终签署：通过数字制作、重演、字幕与播放器验收。** 独立复核人 `/root/review_workflows/P11-product`，2026-12-02。公开频带范围缺陷已关闭。人耳盲听与终句辨认仍未验证。
