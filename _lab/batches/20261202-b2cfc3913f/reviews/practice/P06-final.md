# P06 差点逐洞计分复核 · 独立终验

**通过。** `/root/practice_review` 未参与实现，复验冻结提交 `9452ab6f2acc76f0c1560cb19d84812bbe8bcf06`、项目树 `3d95fef14db4ddca69711df0ec896078495ebee9`。在按提交校验的临时副本上使用 Linux x86_64、Python 3.12.14。检查了原卡建包、旧包显示及原样导出、新包逐九查看、跨版比较、纯行号更动、增加和移除球员及损坏包的拒绝。[逐命令原始输出](P06-final.txt)

- **九洞证据。** 零差点、全轮尚未打的 open 卡显示前后九可计洞数 0/0。只在第 1 洞捡球为 1/0，只在第 18 洞捡球为 0/1，两洞都捡球为 1/1。已交回且存在第 9 洞合法空栏为 1/0。这五人的已知总积分均为零，均有未报告的洞，正式全轮积分留空。两个新增计数让收件人能判断每个九洞的零分是否有记录支撑。
- **旧档兼容。** 从旧 `stableford-return/1` 包展示 Table1 的前后九均有 9 个可计洞，终卡 35 分；Club-27 为 9/6，终卡空。将旧包的 summary.csv 导出并重开，215 字节与旧包内该成员完全一致。公开表 1 的 18 洞积分和分杆再次全部吻合。
- **两次交卡。** 自拟更正 Table1 第 10 洞，毛杆从 6 改为 5，保持报告积分 1。比较旧包和新 `stableford-return/2` 包只找到这一洞；净杆 5→4、复算 1→2，后九 18→19、终卡 35→36，且明确提示自填分差 1。反排全部输入行只列出 52 个 card_line 变化，汇总为空。另建增删球员版本，Added 出现、Table1 撤回均可追踪。改动已封包的 holes.csv 后，compare 退出 1，未输出比较结果。

主要复验命令为 `python -B -m unittest -v`、`python -B stableford.py show demo/return.zip`、`python -B stableford.py export demo/return.zip summary.csv old.csv`、`python -B stableford.py build samples/course.csv corrected.csv revised.zip` 及 `python -B stableford.py compare demo/return.zip revised.zip`。V1 的小计问题和 V3 双包比较均已关闭。赛事数据签署与赛事裁判维持项目声明的适用范围。
