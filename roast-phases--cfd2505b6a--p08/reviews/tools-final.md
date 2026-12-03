# 两锅之间 · V3 独立终验

任务 P08，批次 20261202-cfd2505b6a，冻结提交 4cf1d7ff10aed628205fb8b37f4f74ccdbe4a174。评审者 review_tools，未参与实现。先看交付的工作单与报告目录，再从冻结 Git blob 在临时目录运行。Linux x86_64，Python 3.12.14。

## 独立实录与候选

构造 A.csv、B.csv，表头为 s,T，两批在 0、5、10、15、20、25、30 秒各有读数。A 恒为 0 °C，B 的摄氏数值等于秒数。映射文件两批均设 time=s、temperature=T、unit=C、events_file=events.csv。事件侧表文本如下，第三行留空。

```csv
event,time
CHARGE,0

"DRYe",10
FCs,20
DROP,30
```

moves.json 内容为 `[{"name":"late2","reason":"alternate mark","B":{"DRYe":2}}]`。将这些文件放在 side/ 并执行：

```sh
python roast.py side/A.csv side/B.csv --map side/map.json --candidates side/moves.json --out synthetic
cat synthetic/events.csv
cat synthetic/sensitivity/cases.csv
cat synthetic/sensitivity/anchors.csv
```

实录和候选输出分别把转黄定位到原表第 4 行，一爆第 5 行、出豆第 6 行。V1 的空行偏移关闭。三段 B−A 实录均差为 5、15、25 °C，均可由两端温度均值直接求得；推迟 B 转黄 2 秒后变为 6、16、25 °C，时差 +2、−2、0 秒，覆盖均为 100%。候选注明 B 的原始秒 10、应用秒 12、偏移 +2，仍可据同一行回查。表中干燥相位绝对差按 A / B 时长积分分别为 60 / 72 °C·s，吻合 6×10 / 6×12。

## 成品与上游格式

```sh
python verify.py /tmp/cfd-p08
python roast.py examples/A.csv examples/B.csv --candidates examples/markings.json --out fresh
diff -qr fresh sample-report
```

实录与敏感性目录全部逐字节重现。公开四份 Artisan 夹具的 SHA-256 经检查器核对，完成两组有效批及缺 DRYe 的拒绝路径；在 profile2/4 加同组假设偏移后，褐变时差仍在 −141…−101 秒。练习样例的四个候选则使褐变时差横跨 −10…+30 秒，均差横跨 −0.5874…+3.6143 °C。零共同覆盖与次序冲突的处理也通过。V3 在 CSV 来源定位、真实格式兼容、相位对照及显式候选敏感性范围内通过，未进行现场生产、探头校准或感官验证。
