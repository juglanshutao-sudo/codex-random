# 版本与实验

## V0 · 单口沿换算与缺失

假设三档等重观测可在不分摊未知贡献的情况下保留完整重量。先建立独立试验，输入为 examples/handcheck.csv。判据为三条各 10 g、25% 与 50% 合成 0.75 EVE、第三条仍列为不可测。运行 `python3 experiments/v0.py` 得到 [原始输出](evidence/v0.txt)。本轮未覆盖文件校验、筛选或可交接报表。

## V1 · 从登记 CSV 到可追溯分组报告

实现显式百分号解析、四态观测、全场分母、地层与陶质筛选、分组、清单和审计摘要。对实测附录和单独标注的教学构造进行了两次相同合计的重放。F48D 选区包含 2 片、14 g、0.07 EVE。下面各命令在本目录实际执行，输出目录需尚未存在；复验可替换为新路径。

```sh
python3 rim_account.py examples/handcheck.csv --by context --out demo/handcheck
python3 rim_account.py examples/west_mersea.csv --out demo/west-mersea
python3 rim_account.py examples/west_mersea.csv --fabric F48D --by context --out demo/F48D
python3 rim_account.py examples/west_mersea_teaching.csv --by fabric --out demo/teaching
python3 -B -m unittest discover -s tests -v
```

实际控制台输出在 evidence/v1-*.txt，CSV/摘要/报告在 demo 的四个子目录。七项 CLI 测试覆盖排除未知的分母、总计、筛选、边界、错误和目录保护。V1 待独立评审；之后依据实查结果记录 V2/V3。
