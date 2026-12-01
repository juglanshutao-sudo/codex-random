# V2 独立评审问题及修正

独立评审任务 `/root/review_p05` 检查版本 `2d10bc4`，支持常规与复杂计数，报告了两处输入问题。项目负责人 `/root/p05` 执行修正并作回归验证。

| 位置 | 可复现问题 | 影响 | 修正 |
| --- | --- | --- | --- |
| CSV 解析 | 非键字段含 131,073 个字符时，由于解析器默认上限拒绝合法输入 | 合法数据的审计被中断 | 加入 `--field-size-limit N` 并记录本次应用的限制，帮助中显示默认值 |
| 键解析 | 以 `--key` 指定字面字段名 `a=b` 时被当作一对字段名 | 该列无法通过原有 CLI 选中 | 加入 `--key-pair LEFT RIGHT`，接受字段名中的等号并保持复合键顺序。JSON 报告版本 2 用结构化 `key_pairs` 字段 |

先运行 `python3 -m unittest -v test_join_quota.JoinQuotaTests.test_explicit_key_pair_and_large_field` 观察失败，然后加入修正并复跑所有测试。新用例验证默认上限的报错、显式调高后的成功、字面键对及复合键顺序。见 [修正前](v2-red.txt) 和 [修正后](v2.txt)。

独立复验等待评审者执行。
