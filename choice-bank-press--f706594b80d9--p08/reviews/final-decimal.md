# P08 V4 评分复验

**最终接受 V4。** 原有十进制反例的 16 种作答均通过；只改变最小业务分数单位 10⁻⁹ 的对照包仍会被拒绝。V3 的拒绝与原始事实保存在[上次终验](final-product.md)。

独立产品评审人 data_review，2026-12-03 UTC，Linux 6.18.64、Python 3.12.14、Chromium 156.0.8078.79、CitoLab QTI Components 9.6.2。运行前用 git rev-parse 核实项目树为 `c0bd72e6bac28db91e794a6fa3ae9fcae77226e6`，以 `git archive 117774177229a6a0ec50b65691fae3d017b66200:choice-bank-press--f706594b80d9--p08` 提取本次使用的独立副本。

## 完整作答和真实评分改动

V3 测试保存的原始 GIFT 与本版 examples/decimal.gift 逐字节一致。通过日常接口重新转换并生成参考 CSV，在真实播放器中逐选项点击、提交，重开 JSON 核对返回分数、有效性和浏览器错误。播放器缓存为已锁定模块，启动前由入口核对散列。

```sh
python press.py convert examples/decimal.gift -o actual.zip
python press.py review examples/decimal.gift actual.zip --responses -o scores.csv
python tools/player_check.py actual.zip scores.csv --cache PLAYER --chromium /usr/bin/chromium -o decimal.json
```

| 实际输入 | 真实播放器结果 | 核对细节 |
| --- | --- | --- |
| 原题四项权重 +10%、+20%、+70%、−25% | 退出 0，16/16 通过 | 实测最大绝对分差 10⁻¹⁶；C1+C2 的 0.30000000000000004 保留在报告中 |
| 将 ZIP 单题 XML 中 C1 映射从 0.1 改为 0.100000001，重用原题的参考 CSV | 退出 1，10/16 通过 | C1 单选绝对误差恰为 10⁻⁹。六个评分实际变化的组合均被指出，其余组合不受影响或被 0、1 上下界截断。独立执行 press.py review 同样退出 2，未生成校对表 |
| V1 原有篡改包：第二题增加 min-choices=2 | 退出 1，22/27 通过 | 空答及四个单项作答的分数都正确，但 valid=false，最终均判失败。静态 review 也报出 2..4 与 0..4 的差异并退出 2 |
| 上轮从官方 Moodle 4.5 夹具生成的四题 ZIP 和 26 项参考作答 | 退出 0，26/26 通过 | 浏览器呈现的评分、答案与反馈均匹配 |

上述每次播放器实测均为 0 个浏览器错误。正确十进制包 SHA-256 为 `29f5e35abb5620bf599491009c6cc8f2141dd7701a120d6e8983c48b6d00df82`，改变一个分数步长后的包为 `83cf00ad330cd52aaede84c34c88c78672c0b037f84f42f76bb5823ef6946ab9`。

## 临界值

用同一个正确题包和单独的 5 条参考作答做仪器边界检查，只改 source_score 列，再运行同一 player_check 命令。空答的期望值写为 9.9×10⁻¹⁴，播放器得零，判通过。C1 相对 0.1 的期望上调 10⁻¹³，C4 相对零的期望下调 10⁻¹³，这两项均通过。C2 的期望上调 1.001×10⁻¹³，C3 的期望下调同量，两项均失败。真实播放器报告 3/5、退出 1，符合对两侧含端点的绝对容差约定。独立副本中的 16 项自动测试亦全部通过。

P08-1 的作答基数限制和 P08-2 的浮点假失败均已关闭。验证范围涵盖固定版本播放器的逐题交互和本工具的题库转换、回读；商业 LMS 整库导入仍待单独验证。
