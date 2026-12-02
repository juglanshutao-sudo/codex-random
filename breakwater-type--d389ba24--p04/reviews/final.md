# P04 改稿断点 · 独立终验

**通过。** 批次 `20261201-d389ba24`，冻结提交 `61afe625692af72ea6b0cd543125c3253c0c5e91`。复验人 `/root/check_a` 未参与实现、修正或首轮评审。从该提交独立解出 Git 归档，在 Linux、Python 3.12.14 检验。

| 初审问题 | 复验及结论 |
| --- | --- |
| A · 自由最优同分时额外变更 | 已关闭。对 2,160 组输入分别以 1/128 为断点次级代价重新求解，累计余宽平方为 880,233，变更为 9,798，与修正后整数词典序基线一致。 |
| B · 以同质量基线重算总体与分层 | 已关闭。原自由最优为 10,242 次变更，择优消去 444 次。λ=16 的 4,696 次较同质量基线仍少 52.07%。逐组表和分层统计均可复现；短词、32 列的余宽平方从 16,358 升至 21,206，增加 29.64%，超出总体门槛。 |
| C · 上游改动及长度未变的替换 | 已关闭。从逐例表重数，λ=16 仍有 253/2,160 组出现上游改动，自由最优有 618 组。复现 short、seed 0、32 列、位置 11 增加 4 列的两个上游变更。另有 78 组因词长下限保持原宽。报告已给出数量与反例。复跑 C 的独立全分割判据，18,660 种小输入与动态规划的最优目标逐项一致。 |

原协议规定变更至少减少 25%、累计余宽代价最多增加 10%。与原自由最优相比，λ=16 的变更从 10,242 降至 4,696，余宽平方从 880,233 升至 906,956，分别为下降 54.15% 和增加 3.04%，两项均达标。V3 灯塔样稿的七个有效折中亦可复现；变更上限 1、5、15 时，最佳余宽代价分别为 534、350、122。结论适用于等宽 ASCII 的单词原位替换与所用代价。[协议](../protocol.md) · [逐例数据](../evidence/trials.csv) · [灯塔样稿完整前沿](../evidence/fieldnote-frontier.txt)

在项目副本运行以下命令。5 项测试全部通过。逐例 CSV、汇总 JSON、命令行演示和两个前沿样稿输出均与交付逐字节相同。README 和三份初审的相对文件链接均可解析。

```sh
python -B -m unittest -v
python -B experiment.py run
python -B breakwater.py examples/before.txt examples/after.txt --width 16 >run/demo.txt
python -B frontier.py examples/before.txt examples/after.txt --width 16 >run/frontier.txt
python -B frontier.py examples/fieldnote.txt examples/fieldnote-revised.txt --width 32 >run/fieldnote-frontier.txt
for f in run/*; do cmp "$f" "evidence/${f##*/}"; done
```
