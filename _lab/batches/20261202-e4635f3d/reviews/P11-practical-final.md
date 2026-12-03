# P11 终验 · 同版录音、曲谱和独听排练

独立评审任务 `/root/mediaengine`。提交 `9d281ebc04becc0e208c4d00dd7486e4f9d640fe`，项目树 `cd39752705591960ecab55cf9fddb59b0a24adb6`。以 `git archive 9d281ebc04becc0e208c4d00dd7486e4f9d640fe:ferry-siren--e4635f3d--p11` 取入全新临时目录，使用 Python 3.12.14、NumPy、SciPy、PyMuPDF 和 FFplay 独立操作。初审的七个音频被替换、总谱仍旧的问题已经修复。数字声音版通过终验。

**失败、重试与携带。** 将发行的 performance 拷到 old，添加 note.txt，记录每个文件的 SHA-256。将转速提高 25%，把 rope 改名 cords、章 03 改为 dock，并另外准备删去 subtitle 的坏谱。

- 运行 `python -B siren.py bad.json --out old` 和 `--out unused`，均退出 2，明确提示 subtitle。又将子进程的单文件大小限制为 1,300,000 字节，运行相同两种目标下的好谱，均收到 OS 的 File too large 并退出 2。四次操作后旧目录全部文件字节与笔记一致，新目录仍不存在。
- 解除限制，用 `python -B siren.py good.json --out old` 成功发布。旧章和旧分轨文件名消失，手写笔记保留。独立计算的 11 个 SHA-256 与新 edition.json 一一吻合。把整套目录复制到新位置，以 `python -B check.py relocated/score.json relocated` 成功核对。替换复制版 rehearsal.svg 后同一检查退出 1；其诊断使用 Python 异常堆栈，改谱者最终仍能判明副本核查失败。
- 按 README 使用 variation.py 补尾流 180° 的孔再渲染。原版、加速改名版、单孔恢复版的母带均为 816000 个立体声帧。按各自曲谱的声像系数及三个 WAV 重算，逐样本等于母带；各自的三章按顺序拼回也逐样本相同。14–16 秒独立频谱，原版和补孔版龙骨/缆绳是 160/240 Hz，加速版是 200/300 Hz。

**排练新增流程。** 实际栅格并打开「一转怎样成为和音」分谱。八孔、十二孔横排在同一 0–360° 标尺上，外圈 180° 附近留出最大的 45° 等待；尾流标平均每秒 300 孔。三版 study.wav 均为 217200 帧，即 9.05 秒。以 0、2.35、4.70、7.05 秒为起点，前三段对照各自 14–16 秒分轨按原声像加权、末段对照母带，两端各排除 300 个淡变样本后全部逐样本相等，三处段间各 8400 帧为零。原版 34 秒演出与独听文件均经 `SDL_AUDIODRIVER=dummy ffplay -nodisp -autoexit` 按播放时钟运行到终点。本机没有物理音频输出或直接回听通道。复验结论覆盖数字信号和可跟读的谱面，现场响度、听者辨识率、实体机械音色仍待实听。
