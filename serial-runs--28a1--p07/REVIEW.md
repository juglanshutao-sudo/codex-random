# 阶段记录

## V0 · 两种中断是否会互相覆盖

输入为 [MARC 规范手算例](examples/loc-break.xml)，对照字串排序和按整数二元组排序。若把 8–9 当作馆缺、漏掉 10–11 或将 .10 排在 .2 之前，试验失败。独立脚本直接检查原字段，不调用正式实现。运行 `python3 evidence/v0.py`；[原始结果](evidence/v0.txt) 给出了两个判据的实测值。该轮尚未处理 866。

## V1 · 从 XML 到可打印清单及 CSV

加入按记录选择与分组、双号配对、公开附注、显式中断取界、文字显示、异常转待核和可追溯的字段导出。[演示输入](examples/desk.xml) 中的 6 个记录涵盖 5 份真实规范/教学样例和 1 份合成台席案例。可重复执行以下命令。

```sh
python3 --version
python3 evidence/v0.py
python3 serial_runs.py examples/desk.xml > demo/report.txt
python3 serial_runs.py examples/desk.xml --format csv > demo/fields.csv
python3 serial_runs.py examples/desk.xml --record LOC-BREAK
python3 -B -m unittest -v test_serial_runs
```

[命令和控制台结果](evidence/v1.txt) · [逐项测试原始输出](evidence/tests-v1.txt) · [打印清单](demo/report.txt) · [CSV](demo/fields.csv)。

V1 送审时的覆盖边界包括额外卷期层级、季日、出版频率预测及跨关联组中断推导。[独立复查](reviews/practical-v1.md) 核准原规范示例的打印和 CSV 结果，并提出下列修订。

## V2 · 修正台席误判

先用正式 CLI 对 [五条合成记录](examples/review-cases.xml) 复现四个问题。原始输出中确有 `v.6-9`、错误合并及空指标异常。[V1 复现](evidence/v1-review-reproduction.txt)

|独立意见|修正|实测|
|---|---|---|
|待核端点仍会计算具体缺口|令两个端点的显示结果共同决定能否计算。|题名重复时留下显式 g 与两个来源，具体范围写为“卷期未定”。左端或右端月份非法时也执行相同限制。|
|不连续的 866 重复关联|归一化并核对多个整数的跨度及数量。|1、3 的输入交馆员复核，1、2 的合法声明仍合并为一条。|
|853 的 $x 被当成内部备注|按标签区分日历变化与非公开备注。|CSV 保留 853 的 01，863 与 866 的私有备注测试均未外显。|
|空指标导致进程崩溃|按两个原始属性分别检验长度；异常原值存为数组。|空值的 863 定位为待核，同集合随后一条正常显示 v.12。|

运行 `python3 -B -m unittest -v test_serial_runs test_review` 与 `python3 serial_runs.py examples/review-cases.xml`。该轮 16 项测试通过，完整控制台及 CSV 实例见 [V2 原始结果](evidence/v2.txt)。未闭项为进一步用实际馆藏规范对照双层区间与年代中断。

## V3 · 用三种真实范例复验

加入 MARC 讨论稿示例中一卷一期至七卷十二期的两级闭合区间渲染，按四个原始数字显示首末卷期。纯年份的同字段中断现在可以显示两端间的年份。增加已出版规范的换卷日历实例，逐项查证 853 规律、863 摘要和 $w=n。 [来源表](SOURCES.md) · [规范实例清单](demo/reference-report.txt)

执行 `python3 -B -m unittest -v`，22 项通过。重新运行 V0，逐字节比较 V1 的两份演示与 V3 的两份新演示；四次比较均成功。[原始控制台](evidence/v3.txt)

当前已交独立复验。仍限制在卷期及年月，复杂出版规律留作来源，不据此展开单期；季度、跨组中断与实时流通状态仍需查阅馆方记录。

## 冻结版本终审回执

已在声明范围内通过。经验证的代码提交为 b8b398783c95178b73df86ac418d54c9f5c891ec。

- [/root/fieldreview 的复验记录](reviews/practical-final.md)
