# 阶段与复核入口

## V0 · 签号与颜色

目的为排除“覆盖了每一对棋手，但分错轮次或颜色”的实现。先从 FIDE 手册逐行提取轮次及白黑签号，保存于 tests/fide-berger.txt。每行前三个部分分别是偶数场规模、轮次、之后的白-黑签号序列。再运行取模配对试验，按手册棋盘顺序对比；七个规模的 63 轮共 371 个位置全部准确。大小为奇数的场次还需要验证虚设对手剔除和轮空归属。[原始表](https://old.fide.com/component/handbook/?id=184&view=article)

## V1 · 从审表到排名

实现 sheet/audit，以及双循环推荐轮序、按行定位和缺失对局定位、半分计数、判罚、待录和双向交叉表。使用原创五人俱乐部赛表，按人核算得到 3、1.5、2.5、2.5、0.5 分，正式积分总和 10 分，对应十场实战。损坏版本检出 9 条具体问题并暂缓积分。生成双循环 CSV 再重读时得到 20 场待录和 10 个轮空；完成闸门拒绝将其作完赛表。另用重新排列的列及行、三个不同判罚的三人表，核对交叉表的判胜视角及双方判负给零分的处理。

在 Python 3.12.14 上运行以下命令。测试套件的八项测试通过。前两项覆盖全部 3 至 16 人单/双循环和手册表，其他测试通过子进程覆盖 CLI；实际执行顺序由 unittest 决定。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
python3 berger.py audit data/roster.csv data/final.csv --require-final
python3 berger.py audit data/roster.csv data/misprints.csv
```

[sample final](final.txt) · [sample misprints](misprints.txt)

V1 作者复核时主程序 SHA-256 为 57ef8539d90bbea996d62d1ecf24718c3d538d60cc95f913114900b89116203a，测试数据表为 58d87fd66c8418e607e0fb1be89d0e880c69138831505b9da53c71421eeada65。待独立审查后归入相应修正与复验结果。参照工具允许赛事自定破同分规则；本项目实现按积分并列的规程，尚未覆盖特定赛事的破同分条款。
