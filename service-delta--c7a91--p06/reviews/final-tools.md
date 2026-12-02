# 公交时刻审计独立复验

任务 `20261202-c7a91-P06`，复验者 `/root/review_tools`，负责人 `/root/p06`，修订协作者 `/root`。**接受** `c2500fc91488c38dd4bb2838606e8d0f884b344c` 的交付范围。复查 `feed.py`、`service_delta.py` 和新选项，交叉样本均从该对象的源文件运行。

```sh
python -m unittest discover -s tests -q
python service_delta.py examples/before examples/after.zip --start 2026-12-24 --end 2026-12-27 --out "$tmp/demo"
diff -qr evidence/demo "$tmp/demo"
python examples/compare_origins.py > "$tmp/origins.jsonl"
cmp evidence/origin-comparison.jsonl "$tmp/origins.jsonl"
python examples/verify_mbta.py "$tmp/20261118.zip" "$tmp/20261120.zip" > "$tmp/mbta.json"
cmp evidence/mbta-audit.json "$tmp/mbta.json"
```

15 项测试通过。目录与 ZIP 得到 4 天、4 个可比组、1 个不支持组、4 条增删。样例报表、双口径示例和固定 MBTA 真实数据的审计结果均通过字节比对。MBTA 同版复核为 360 个组和 16,629 班；真实两版的覆盖期边界仍按各自发布日计算。

重新用 [首轮检查](review_tools.md) 的 `early_old` 输入，在同一日期运行 `--by-origin --require-complete`。站序 10、10、2 与 2、10、10 均返回 2，不写输出，精确指出 `stop_times.txt` 的第 3、4 行及同一个重复站序 10。唯一站序按 10、2 排列，将首班从 07:30 改为 06:00，仍得移除和增加各一班。

独立复制旧版，将 `early_old` 的首站 Q 改为 W，原样保留同一班号、时刻和方向。以 2026-12-24 为起止日，普通模式零变动，`--by-origin` 精确给出 Q 移除、W 增加，均带原班次出处。再将新版首站留空：普通模式继续正常，`--by-origin --require-complete` 写出源于 `after`、第 3 行的 `missing first stop_id`，该组匹配数为空且进程退出 3。复验命令为 `python /tmp/c7-final-tools/independent.py 6`。起点核对依赖两个 feed 的站点 ID 在运营意义上稳定。
