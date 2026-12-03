# P09 十进制边界修正独立终验

批次 20261202-05fda3b412，无 Dot。评审 /root/field_review，未参与产品设计与开发。对象 bdaf0c286c1de9af158e23ffb038692a4efbb66d，取已冻结的 profile-quartercar--05fda3--p09 副本 /tmp/05f-field-p09v4。环境 Linux x86_64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。核对 roadiri.py 的 window_grid、排除范围搜索和共用事件边界，实跑原问题和新提取的邻近输入。

**前次遗留的窗边界缺陷已关闭。** 生成 0–20 m、步距 .25 m 的两侧相同正弦轮迹。在每个用例从 JSON/CSV 运行 python -B roadiri.py，单独用 Decimal 枚举数学候选并直接比较开闭边界。下表三列分别将排除起点向小值移动一个 binary64 步长、取精确十进制值、向大值移动一个步长。三个输出对象 left/right/paired 各自吻合。

|窗宽／滑步／排除区间|小一个可表示数|恰好相接|大一个可表示数|
|---|---:|---:|---:|
|.1／.1／[.3,.4]，200 个起点|198|199|199|
|7.62／.25／[8.12,8.2]，50 个起点|19|20|20|

正好相接时第一事件分别到 .3 和 8.12 m，旧版误报 .2 和 7.87 m。确有 1 ULP 重叠时都应剔除该窗，修正后仍然剔除。原始探针 p09_decimal_case.py 生成 extra.csv、extra.json，再跑同目录 p09_grid_final.py 可重现本表；两脚本均需放在项目的临时副本内。实现将配置的十进制里程化为统一分母的整数刻度，分别生成数学起点与终点，避免再次将两个二进制浮点数相加。

**其余交付复验。** 原 p09_cases.py 的 2、3、5、10 段同形断面首峰均为 .5 m；三采样点、足以初始化但不足滤波基长的情况两侧均为 applied/filter_tail。运行 python -B -m unittest discover -s tests -v 19/19 通过，含 1e-10 m 免计和截尾。再次执行 tools/reference_events.py --save regen.json --oracle /workspace/scratch/05f-iri-oracle，固定公开程序复得 2,161 窗、173 达标、13 事件和相同峰位置，最大峰误差 3.5742964144e-11 m/km。产物与随附事件 JSON 逐字节相等，原 120 m 示例的报告、审计 CSV 也逐字节一致。

已报告的 P09 软件缺陷在该冻结版本全部关闭。现场 ProVAL 与量测校准属于尚未进行的外部验证，结论限于已声明的离散计算、工程审计和可复算样例。
