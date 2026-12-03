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

当前状态为待独立评审。已知覆盖边界包括多层卷期、季日、出版频率预测及跨关联组中断推导。待评审核查文字替代范围、区间表达和审计行能否满足台席查证。V2 和 V3 待独立意见返回后执行。
