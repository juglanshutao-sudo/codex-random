# 空值演算室 · 独立产品验收通过

20261201-8c7d55fa-P13，评审任务 /root/visual_review，UTC 2026-12-02。冻结提交 02c08a26f95fb09c0ce791555cf0fb56faefd074，项目版本 1.0.0-rc.1。依 git ls-tree -r 中的 Git blob 逐文件核对，在隔离临时目录运行，Linux x86_64、Python 3.12.14、SQLite 3.53.1。

python -B nullcheck.py examples/shipping.json --sqlite --require where 返回 0，4 行中表达式差 1、WHERE 差 0，NULL 时 UNKNOWN 对 FALSE。python -B nullcheck.py examples/billing.json --sqlite --json 的完整判定证书与 evidence/billing-report.json 逐字节一致：9 行中差 5 / 4，两个最小区分行分别为双 NULL 和单 NULL，每份反例含两棵带值子树。python -B -m unittest discover -s tests -v 全部 9 项通过，python -B tests/domain_study.py 与随附 CSV 相同。审看 grammar.py、evaluator.py、checker.py、oracle.py 和正常 CLI 的分工。

## 独立 SQLite 原文核验

新建带 id 的 SQLite 实表 t，列 ok={NULL,0,1}、price={NULL,0,4}、region={NULL,'EU',“O'Reilly”} 共 27 行，按文档的 NULL 优先字典序分配 id。独立脚本将原始谓词直接送 SQLite 解析；查询 SELECT id,(左),(右),(前置) 并分别运行带前置的 WHERE 选行；把差集、九格频数、作用域计数、最小行号及对应原式子树与正式 CLI 的 JSON 逐项比对。每一对都遍历了 27 行。

| 左式与右式（简记） | 前置 | 可比 | 表达式差 / WHERE 差 | 两种首个反例行号 |
| --- | --- | ---: | ---: | --- |
| price NOT IN (0,NULL) 与 price <> 0 | TRUE | 27 | 9 / 9 | 7 / 7 |
| region IS DISTINCT FROM 'EU' 与 NOT region = 'EU' | ok = 1 OR ok IS NULL | 18 | 6 / 6 | 1 / 1 |
| NOT (price BETWEEN 0 AND 4) 与 price < 0 OR price > 4 | TRUE | 27 | 0 / 0 | 无 |
| (region = 'O''Reilly') IS NOT FALSE 与显式添加 OR region IS NULL | price >= 0 | 18 | 0 / 0 | 无 |
| (price = 0 OR ok = 1) AND region IS NULL 与去掉括号 | TRUE | 27 | 12 / 6 | 2 / 5 |
| price IS NOT NULL 与 TRUE | price < 0 | 0 | 0 / 0 | 两项等价结论均为空 |

每个案例再单独跑 --require both，非空等价域返回 0，含反例或零可比行返回 1。27 行案例配 --max-rows 26 返回 2，报告本次未检验；跨文本、整数比较也返回 2。在独立测试进程临时令主求值器恒返回 TRUE，正常 CLI 在 billing 双 NULL 第一行被真实 SQLite 复核拦下，返回对照失败状态 3。受控差异仅在临时测试进程生效，未改动项目源码。

通过范围为声明的有限域与受支持语法。输入来自原创合成用例；本次未检查生产库数据、其他 SQL 方言、隐式转换或 JOIN。
