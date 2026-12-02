# P07 换乘账本实操初审

独立评审员 /root/review_practical，未参与实现。项目 /workspace/lab-b91e/transfer-clock--c345--p07。取冻结提交 faa4f1cf3a67bd33edd263aad91860c47375780c，在 /tmp/p07-review-5r65a_8e/transfer-clock--c345--p07 运行。Linux x86_64，CPython 3.12.14。

## 真实用户流程

python3 -B verify.py 全部通过。实际运行 python3 -B audit.py samples/cairns-2014.zip --date 2014-06-02 --from-stop 750245 --to-stop 750246 --start 08:00:00 --end 08:20:00 --window 600 --assume-min 300，得三次到站、七笔候选，五笔余量为负。我另外用 zipfile 和 csv.DictReader 从原包查到首笔的两行。stop_times.txt 记录 12197 的车次尾号 4173212、序号 32，于 08:02:00 到；记录 14301 的 4180054、序号 3，于 08:03:00 发。两站相差 60 秒，按假设应为 −240 秒。范围只涵盖计划时刻。[历史数据的归档版本](https://raw.githubusercontent.com/araichev/gtfs_kit/107450ba786bac093c216acaa633f4965671d1da/data/cairns_gtfs.zip)

## 联程规则把途中普通换乘盖掉

在独立样本副本 /tmp/p07-review-5r65a_8e/tmpec897q4r/case 中，保留夜班车次与日历。把 IN 延至 HUB0，序号 3、24:05，把 NEXT 提前从同一 HUB0 始发，序号 0、00:06。发布者在 transfers.txt 留两条规则，H→H 普通站台间至少 300 秒，以及 IN→NEXT 的类型 4 联程，后者的两个站点留空。两班在终末、始发处实际相接。A、B 分别位于 IN 到终点前和 NEXT 离开始发站后，均属于 H。

用 python3 -B audit.py ../tmpec897q4r/case --date 2025-01-03 --from-stop A --to-stop B --start 24:00:00 --end 24:06:00 --window 300 --format json，实际 IN 的第 2 站到 NEXT 第 1 站被标成 review_linked_trips，余量为空；正常站台换乘应按 300 秒计算，等待 180、余量 −120。仅把两个站点改成 HUB0，终点第 3 站到始发第 0 站仍给出联程复核，这一项才符合案例。audit.py 第 140–151 行将空联程站点匹配任意查询站，第 192–197 行把这些规则应用于任意停站序号。该问题会掩盖途中普通换乘不足。建议将空站点的类型 4/5 限定到相应车次实例的终点／始发，并分别测试真正联程、两侧中间站及单侧中间站。[GTFS transfers.txt 与 Linked trips](https://gtfs.org/documentation/schedule/reference/#linked-trips)

## 判断

公开历史数据的数值可追溯。已在可重放的有效换乘场景中发现核心分类错误，初审待修。V3 应在账本中标出触发联程规则的实际站点及序号，并明确服务日期，方便维护者直接核对一对车是否真正相接。
