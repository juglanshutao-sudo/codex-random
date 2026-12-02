# P04 最终独立复现与反例审查

项目 `20261202-c7a91-P04`，审查任务 `/root/review_replay`，冻结提交 `9f7e528ae025ca710cda368110aab334dd8a01bf`。用 `git ls-tree -r` 及 `git hash-object` 逐项验证版本后，在新的独立临时目录从头运行。运行时为 Python 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8；需要 SciPy 的项目使用 1.17.0。

```sh
python -m unittest -q
python study.py run --out ../p4-main
python study.py report --raw evidence/main/trials.csv --out ../p4-report
python permutation_study.py --out ../p4-perm
```

11 项测试通过。主实验 2,048 行误差与 `evidence/main/trials.csv` 逐行吻合，SHA-256 为 `cbda6879e839638004867036d7d9c85e8abc7d7d2de8b493cb9461421145113f`。原预算下相对倒序与 IID 的区间上界 0.198753、0.052625 均通过登记阈值。追加试验与 `evidence/permutations/` 的 512 条原始误差、128 行方差剖面、4 行统计全相同；两套报告、图像与其各自冻结输出相符。独立重算导入报告中各衍生文件的散列均吻合；其清单 `kind=reanalysis` 保留实际使用的 CSV 摘要。

上轮故障复测：复制合法原始表，在第二行分别追加 `,orphan`、追加一个逗号、移除最后字段，三次执行 `study.py report` 都以状态 2 退出，报 `Expected 7 fields at row 2`，输出目录均未创建。测试套件的同路径覆盖、替换成两倍原早序误差数据及哈希跟踪测试也通过。

新种子 427106、128 次独立网、同一网内每种排列 1,024 点。早序、相邻交换、右移八位、倒序的 RMSE 为 0.00145411、0.00149020、0.00324349、0.00650773。99% 截断维度依次为 12、12、20、32，叠加维度均为 3。相邻交换比 1.02482 只是这批观测的点估计；追加表提供尾部贡献并将此比较限定为描述性。其余方向数、位深及被积函数仍超出本试验范围。

**验收：通过。** CSV 边界、再分析来源及独立追加试验满足本轮复现要求。
