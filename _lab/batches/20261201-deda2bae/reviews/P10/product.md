# P10 独立产品评审

实际 task ID `/root/science_repro`，未参与实现。审查 V1，commit `dd7fd502a6d5d2ff0e555eae71d499cc428ffad8`，项目 tree `437c516ab653b9fd664ccf18f90938d2f70d32f2`。2026-12-01 UTC，Linux x86_64、Python 3.12.14。先看 table.png 与 pocket.png，写完同目录 visual.md 后才读取设计、代码、测试。后续试玩在冻结快照的独立终端 PTY 完成。

## 单人从开局到胜负

```sh
d=/tmp/independent-deda/p10
NO_COLOR=1 python3 -B parlor.py --seed 426 --save "$d/solo.json"
```

实际键入以下各行。第一轮 C→CL→CLA→CLAN，Ada 接 N 成词失分。replay 逐手展现她的有限笔记本误判。“You 1 / 0 Ada” 与宽屏图一致。

```text
c
a
replay
next
challenge
next
x
fold
next
challenge
replay
quit
```

第二轮 Ada 先出 H，遭质疑后给出 HALO，比分 1/1。第三轮玩家出 X，Ada 质疑，玩家 fold 后 1/2。第四轮 Ada 用 YANK 为 Y 举证，1/3 达到赛末。另开进程执行 `python3 -B parlor.py --replay "$d/solo.json"`，逐字等于 evidence/evening-replay.txt。probe.py 完整输出也与 evidence/v0-tree.json 相同（777 个可达分叉、596 个深度至少三的分叉）。test_parlor.py 九项全过。

## 独立双人挑战及恢复

以 `python3 -B parlor.py --duo --seed 31 --save "$d/duo.json"` 入座。空桌键入 challenge 得开局须先出字母的提示。逐条输入 c、a、challenge、study ca、prove ca!、quit。A 质疑 B 的 CA 后，局中 study 被阻止；非法证词格式给出重试提示。收据仅含 c、a、challenge 三个有效命令。

用 `python3 -B parlor.py --load "$d/duo.json" --save "$d/duo.json"` 重开。正确重建“Seat B, give a longer house word beginning CA”。实际输入 prove cabin、replay、study ca，CABIN 成功让 B 得分，封盘后研究模式可对比 B→CABIN、G→CAGE 等分支。接着 next、c、a、challenge、prove yarn、replay、quit；对换先手后的第二轮，词库收录的 YARN 不以 CA 开头，A 举证失败，B 的累计比分为 2。第二次回放说明“YARN does not extend CA”。将待举证收据另存后附一个 next，再尝试 --load，返回 2，并明确指出 Invalid receipt move 4。

## 参照与结论

WordWrangle 的逐字对局、质疑和交替先手形成完整可玩的三分赛。Peter Theobald 的词典树逆推用于 Ada 的有限记忆和封盘后的全词库分析；实玩可区分误判与真实成词。Byrdseed 的课堂复盘思路通过逐手收据和证词落地。V1 的回放面对多个可选字母时仍需手工转到 study，比照同一步的玩家信息和替代路径有深化空间。宽、窄截图的两处文案问题见 visual.md。支持冻结版在公开有限词库、单机英语对局的范围内交付。
