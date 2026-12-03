# 作品迭代与验收

## V0 · 保留余势

先记录 [可证伪目标](evidence/v0-plan.md)，再运行 `python tests/v0.py`。单粒在左端受正倾角时首先撞 1 号挡片，右端同向和水平静止均无碰撞。在飞行中翻转得到 1、2、3、3、2、1、0 的接触序列。完整输入在脚本内，[原始结果](evidence/v0-results.json) 可逐项比对。证据限于已列初始条件。

## V1 · 让动作成为可重演的作品

创作 57 秒三乐章及连续动作谱，生成 6,588 条碰撞、立体声母带、图谱和台账重放入口。6 项自动检查通过，原谱重演的整份 FLAC 字节一致。FFmpeg EBU R128 量得 −12.1 LUFS、20.6 LU 响度范围、−1.8 dBTP；L/R 相关系数 0.1732。用 FFplay/SDL 虚拟音频输出跑完整曲 57 秒；向评审端传送短试听片时该端报告不支持音频输入，没有人耳音色判断。独立初审另外在 Chromium 播放、定位并验证暂停。V1 虽有逐次碰撞台账，尚无承诺的分轨；图谱只会绘制原作。保留 [V1 图谱](evidence/v1-listening-score.png)。

## V2 · 让其他人的谱也能印出来

根据 [独立初审](../_lab/batches/20261202-3a62e0c216f4/reviews/creative/P10.md) 第 2、3 项，正常 perform 入口现由实际 score 的标题、时长、段界、手势及本次台账生成中英文图谱；双色碰撞增设不同斜率的印刷记号。演奏目录保存该次动作谱快照。measurements 改从指定目录解码实际音轨。新增中文说明、操作例和三项查阅记录。

`python tube.py perform tests/fixtures/two-scenes.json 新目录 --format wav` 生成 2 秒谱，段界 0.82 秒、30 次接触；已查看原作与新作的实际 PNG，标题、段界、双向图例都可读。测试另生成零碰撞空谱、改名及移界版本，7 项检查通过。字形依赖系统字体，中文推荐 Noto Sans CJK。

## V3 · 分轨复原母带，短段呈现记忆

对初审第 1 项，把端盖和内挡片沿同一总线增益分配，加入 24 位分轨和可执行的求和校验，同时保留已发行的 16 位母带。对初审的同未来动作建议，将正/负两种历史交叉配对“延续/清零”，新增 9.8 秒四句短段，统一母带增益，各句的首触与轨迹可在 JSON 和台账定位。[分轨空差结果](evidence/stem-null.json)　·　[分章实测](evidence/measurements.txt)

| 实跑项目 | 结果 |
|---|---|
| `python tests/check.py` | 9 项通过，包括无碰撞、单独端盖/单独挡片、双向记忆、短谱生成、无效输入、母带重演和分轨求和。 |
| `python tube.py perform score.json /tmp/P10-3a62-final` | 全套输出成功；母带与台账各自和 V1 按字节一致，分轨目录与发布品一致。原 FLAC SHA-256 为 `76a52ae8d2fa1ae97f13953e4e295d97b5653b9c4d041e2890cbc492ccddbbed`。 |
| `python tube.py replay demo/contacts.tsv /tmp/P10-3a62-v3-replay.wav` | 解码为 s16le 的 SHA-256 为 `4877315672329fbe78d700a961acaa164aa249e47135313a84ab043397ef752a`，与原母带相同。 |
| `python tube.py stems demo/contacts.tsv /tmp/P10-3a62-v3-stem-replay` | 两份 FLAC 和 mix.json 与随附分轨逐字节相同。 |
| `python evidence/stem_check.py demo` | 2,513,700 个双声道帧，5,027,400 个采样值在统一增益后全部相合。端盖/挡片轨的采样峰值分别为 −7.14/−5.81 dBFS。 |
| `python evidence/memory.py 新目录` | 合成四句，重建结果与随附短片按字节一致。两个清零条件首触都是 6 号，两种延续条件分别为 10、2 号。 |
| 只将 51.2 秒的倾角从 12° 改为 30°，再按正常入口演奏 | 50–54 秒接触数由 61 增至 328，整曲 6,855 次接触。 |

本环境无可用声卡；FFplay 的虚拟输出以及 [Chromium 媒体播放窗口](evidence/playback.json) 检查解码、时钟推进、跳转、暂停和静音段。未组织听众试验；不据此判定物理拟真度或主观混音质量。9 个测试用例、模拟中的一根筒和一组材料不能覆盖其他真实乐器。迭代后交批次独立复核。
