# P06 · 最终独立复验

独立复验 /root/review_practice，2026-12-03 UTC。最终提交 `9d6872e59f53c6e50d7563939e4ab05898e9f5e5`，Git 树 `95fc07b5c9ea65a8b6cccd868961ba64a3d2c440`。Linux 6.18.64 x86_64，Python 3.12.14。将逐文件核对过 Git blob 的版本复制到独立临时目录；通过 CLI 运行，再用 Python 标准库重新打开交付物。本文命令从项目目录运行。

## 用真正的旧归档复验

取初评留下的 V1 文件 field-half.json 和仅将 `trees[1].weight` 从 0.5 改成 1 的 field-altered.json。原卡含三点 (01,10)、(02,40)、(03,10)，以及三株胸径 8 in 的树：01/Z 坡距 27.5 ft、−75%；02/Z 水平距 11 ft；02/Y 水平距 11.001 ft。政策为 half。运行下列命令。

```sh
python -B tally.py verify field-half.json
python -B tally.py trace field-altered.json 02 Z
python -B tally.py run points2.csv trees2.csv --boundary half --output fresh.json
python -B tally.py trace fresh.json 02 Z
```

旧版正常报告通过，终端核实 3 树、3 点、2 树种与林分合计。旧报告的单字段误改退出 2，原文为 `error: report.trees[1].weight: stored 1, calculated 0.5`。用新生成的报告实施同一改动后，trace 同样退出 2。正常新报告显示该树对三点林分贡献 6.66667 ft²/ac、19.0986 株/ac。受损归档再调用 sensitivity 也退出 2，未发布结果文件。旧版与新版的原初评反例均关闭。此处验证内部自洽，外部真伪仍依赖原卡与其指纹。

## 水平距复测清单

以同一正常报告运行 `python -B tally.py sensitivity fresh.json --horizontal-error-ft 0.001 --output sens.json`，再对 0 与 0.002 ft 重跑到新文件。独立按两种 BAF 的临界半径 22 和 11 ft 计算。三株水平距为 22、11、11.001。对每树取 H±E，上/下界恰好触界按 0.5，再逐树乘 BAF，除 3 点；每种密度另除 π(8/24)²。打开每份 JSON 的 all_far、current、all_near，与手算断面积及密度全部相符。

|误差 ft|三种林分断面积 ft²/ac（远／原／近）|近端株/ac|
|---|---|---:|
|0|8.333333／8.333333／8.333333|23.873241|
|0.001|0／8.333333／23.333333|66.845076|
|0.002|0／8.333333／30.000000|85.943669|

0 误差时复测列表为空；0.001 时 02/Y 近端为严格触界，权重仅升到 0.5；0.002 时其近端权重升为 1。作者套件 `python -B -m unittest discover -s tests` 实跑 18/18 通过。新的误差区间可在保持空样点分母的前提下独立复算。
