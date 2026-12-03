# P06 · 角规现场卡归档与重开 · V1

独立评审者 /root/review_practice；运行于 2026-12-02 UTC。冻结提交 fcc3cf422d56fd98f0cb72ce7657de17eefafacc，树 5dc13aae8ca230261bc4e92c520190141da25942。Linux 6.18.64 x86_64，Python 3.12.14。按 git ls-tree 的 blob SHA-1 逐项匹配工作树后，复制冻结文件到 /tmp/practice-9b-drV3fi，各命令在隔离目录运行。输出由另一次文件打开读取。

## 公开调查卡

运行 `python -B tally.py run examples/clemson_points.csv examples/clemson_trees.csv --boundary half --output clemson.json`，重开 JSON 核对五株，站级 50.000 ft²/ac、102.894 株/ac，两树种为 92.834 与 10.060 株/ac。Clemson 的材料解释了抽样命中机会与胸径的关系。[Clemson，How to Conduct a Timber Cruise](https://lgpress.clemson.edu/journal/how-to-conduct-a-timber-cruise/)

另从 Alabama 表 15.3 独立录入 12.7、12.0、5.5、13.6、14.5 in 五株 pine，同点、BAF 10，prism-in。程序为 50 ft²/ac、103.34348086139832 株/ac，与独立公式 sum(5760/(πd²)) 相同。原表逐株取整相加为 11+13+61+10+9=104，差 0.657 来自舍入顺序。表 15.2 八点数 10、9、9、7、11、8、9、9 展开 72 条测试记录，CLI 给出 90 ft²/ac；此处胸径是占位数，这张表只验证断面积。[Alabama Cooperative Extension，第 15 章，表 15.2–3](https://www.aces.edu/wp-content/uploads/2022/02/Chapter-15_FOR-2082_021622L-G.pdf#page=4)

## 独立边界与重开

用 README 的标准表头，样点为 (01,10)、(02,40)、(03,10)；树卡正文如下。

```csv
01,Z,oak,8,slope,27.5,-75
02,Z,ash,8,horizontal,11,
02,Y,ash,8,horizontal,11.001,
```

运行 `python -B tally.py run points2.csv trees2.csv --boundary half --output field-half.json`，再试 in、out 到新路径。两株恰好触界，第三株超界 0.001 ft。三点林分断面积依次为 8.333333、16.666667、0。half 的总株数为 23.87324146/ac。用 `python -B tally.py trace field-half.json 02 Z` 重开，坡度无关的这一株半权重，点内贡献 20 ft²/ac、林分贡献 6.66667 ft²/ac。删除首株坡度再以旧输出名运行，退出 2，定位树卡第 2 行，旧 JSON 逐字节保留。inventory.measure 以有理数比较距离平方，estimate 将空点计入分母。作者套件 `python -B -m unittest discover -s tests` 实跑 9/9 通过。

## 需修订的归档一致性

复制报告到 altered.json，只把第 2 条树的 weight 从 0.5 改为 1。运行 `python -B tally.py trace altered.json 02 Z`，退出 0，同时显示 `Decision boundary · policy half · weight 1` 和 `At point: 20 ft²/ac`。按原胸径、水平距和政策，权重应为 0.5；权重 1 对应贡献 40。原卡指纹仍然相同，修改发生在报告内。tally.trace 直接显示保存的派生字段。这会让收件人接受自相矛盾的调查结论。建议重开时按原始量测、BAF、政策复算并报告冲突字段。复验应同时运行正常与单字段误改的报告，正常报告仍可离线追溯。
