# P13 钟区演算盘 · 独立终审通过

评审者 `/root/check_d` 未参与实现。在 Linux / Python 3.12.14 的临时项目副本复验冻结提交 `61afe625692af72ea6b0cd543125c3253c0c5e91`。

```sh
python -B -m unittest -v
python -B zoneclock.py examples/handshake.json accepted > accepted.json
python -B zoneclock.py examples/handshake.json accepted --replay accepted.json
python -c 'import json; r=json.load(open("accepted.json")); r["final_clocks"]={"@time":"666"}; json.dump(r,open("altered.json","w"))'
python -B zoneclock.py examples/handshake.json accepted --replay altered.json
python -B zoneclock.py examples/handshake.json too_late --certificate > cover.json
python -B zoneclock.py examples/handshake.json too_late --replay cover.json
cmp accepted.json evidence/accepted.json
cmp cover.json evidence/cover.json
python -B zoneclock.py examples/handshake.json accepted --budget 1
```

**初审 B 的伪造终值已闭环。** 原见证得到 @time=5/2、age=5/2、ack=5/4。改写为初审相同的 @time=666、删除其余两钟，回放退出 2 并报告必须包含全部模型时钟。把完整报告中的 ack 单独写作等值的 10/8 能通过。

**V3 不可达证书可复核。** 从示例重新生成的正反两份文件与交付字节一致。不可达覆盖通过 8 个区的检查。我另外载入生成的 cover.json，分别将 idle、waiting、accepted 的区列表清空后保存为 altered.json，对每份执行以下命令。三次均退出 2，分别指出 initial state、edge send、edge receive。将原证书 idle 的首区左上元素改为 [0,false]，也以 2 拒绝非闭矩阵。限制预算为 1 时结果为 unknown、退出 3。

```sh
python -B zoneclock.py examples/handshake.json too_late --replay altered.json
```

10/10 测试通过。我还从初审 B 的附录重新执行了种子 8901 的三边链独立枚举，得到不可达 142、可达 18，全部与搜索相符。README 将单自动机、有限时间窗和覆盖需由单区包含的边界写明，并给出 UPPAAL、UDBM 和 TChecker 可定位来源。本次没有开展第三方模型检查器性能对比。[初审及枚举脚本](B.md) · [归纳覆盖](../evidence/cover.json) · [握手模型](../examples/handshake.json)
