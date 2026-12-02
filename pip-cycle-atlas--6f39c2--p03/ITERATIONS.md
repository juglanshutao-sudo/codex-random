# 实验与实现记录

## V0 · 2026-12-01

首要风险是把平局丢掉、把一个环按三个起点计三次，或把相同谱误读成简单的面数效应。先在独立临时目录用 `oracle_paths.py` 穷举已发表的六面对照，再依据预设九个参数组合运行 `oracle_grid.py`。两步路径的全体分类复现论文计数。允许重复时 9/9 过线，单骰内互异时 1/9。输出保留了全部零解条件与各个最弱边等级。初次实验脚本与原始输出保存在本目录。

四面和六面互异骰的数字完全相同是先观察到的现象。登记时保留原阈值，加入补集命题与另一组未测上限作为验证域。随后以 `oracle_duality.py` 枚举 377 个预算，分别建立原像与补像的直接对局表，另行枚举全部标准补域核对双射，三项差异均为零。开放一般规模的结论来自 README 中的双线性恒等式。

## V1 · 2026-12-01

V0 计算专用的固定网格，需要逐个考察三元组。V1 增加可指定预算的 CLI、剪枝生成器、整数权重阈值图和位集合三角计数。相邻阈值之差同时给出精确频数、最优数量、定向见证；互异模式生成完整补域、重建对局并给出独立的对偶谱。增加不可行参数、零解、规模边界、存档复算、损坏存档和 CLI 错误路径。测试中的手算例起初将 (1,2,2,3) 对 (1,1,2,4) 错记作 (8,4,4)。按四行逐面重计，胜数分别为 0、2、2、3，改正期望值为 (7,4,5)，生产算法无需修改。

复算证据文件可运行以下命令，所有比较应无输出。两套算法核对全部 18 份谱、全部 377 个留出预算和每个极值见证的逐面对局。测试最后一项涵盖阈值之上的环、平局断环和旋转去重。

```bash
python3 oracle_paths.py > /tmp/pip-paths.json
cmp /tmp/pip-paths.json evidence/v0-paths.json
python3 oracle_grid.py > /tmp/pip-grid.json
cmp /tmp/pip-grid.json evidence/v0-grid.json
python3 oracle_duality.py > /tmp/pip-duality.csv
cmp /tmp/pip-duality.csv evidence/v0-duality.csv
python3 atlas.py study > /tmp/pip-study.json
cmp /tmp/pip-study.json evidence/study.json
python3 atlas.py solve 4 10 22 --distinct > /tmp/pip-demo.json
cmp /tmp/pip-demo.json fixtures/dual-4.json
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v
```

320 枚可行骰的上限控制精确矩阵使用的二次空间。阈值的数量取决于面数与预算，最大重复条件实测含 227 枚骰。网格未覆盖所有点数预算；允许重复的模型没有单次使用每个标签构成的普通集合补运算。后续可研究当每个标签库存为 r 份时，多重集取补是否仍能保留整张图，以及库存不均匀时会出现哪些失败例。

## V2 与 V3

三名独立评审发现无可行骰子也会返回已验证的负预算补集。V2 将这种情况明确标成 empty-domain，测试覆盖 2 面、标签上限 3、总和 10。V3 将普通集合补推广到等库存多重集，并增加穷举边权和不均匀库存的反例生成器。README 给出双线性证明，两个 evidence/stock 文件保留实际关系与完整反例。运行 `python3 -B -m unittest discover -v` 与 README 的两条 stock 命令可复验。
