# P05 · 余丝排单 · 独立工作流复核

目标为 FDM 工坊交班时从可用料中分配整单。项目 spool-queue--891262b57f--p05，提交 `7a392e184db5d024fac668ad84e8b4296b7b9ada`。审查者 `/root/review_workflows`，未参与项目实现。2026-12-01，Linux，Python 3.12.14。依据 git ls-tree 列出的 blob SHA-1，逐字节核实并复制了四个待审项目共 75 个文件，只在复本和审查暂存目录操作。

读过 spool_plan.py 的解析、评分、状态缓存、重建和平局选择，以及 CSV 样例和测试。由普通入口运行 `python -B spool_plan.py examples/spools.csv examples/jobs.csv > shift.json`。与仓库 evidence/shift.json 经 cmp 比对相同。原始目标为 `[1,3,0],160.2 g`，handle 去 B，两只脚去 A；A/B/C 实际预计剩余分别为 5.0/2.5/11.0 g，拒单依次为 allocated_elsewhere、single_spool_capacity、no_compatible_spool。`python -B -m unittest -v` 报告 6 tests OK。

独立脚本 check05.py 生成 29 批新 CSV，实际调用命令行。每批三卷五单，含通配颜色、精确到 0.1 g 的余量，卷号故意按 Z/B/A 录入。独立枚举每批 4⁵=1024 条路径，用逐层计数、总克数和输入顺序比较。原始输出为 `29 public CLI schedules; 29 x 1024 candidate vectors; every objective and tie allocation matched`。固定陷阱的原始结果为 `('A','Z','B','~','~'), (3,0,0,22)`，计量为十分之一克。`python -B spool_plan.py examples/spools.csv ../../badmass.csv` 对 0.09 g 输入返回 2，错误指出第 2 行、允许一位小数，stdout 为零字节。已保存并解析独立输出样例。

结论 PASS。小队列最优性、平局、保留量与交班输出均经重测，未发现需修正的问题。覆盖以小型合成工单和精确重量为限，未实际称盘或执行打印。

## 最终独立复核 · 2026-12-01 · PASS

最终候选 `33fad22de0d88738a9680ad940a7f1a8d974c1bd`。四个项目的 134 个受测文件按 Git blob 核对后复制到新工作目录。此前版本通过，本次增加强制插单与切片精度的交叉测试。在本项目根目录执行下列命令。最后一条运行随本报告附的探针。

```sh
python3 -B -m unittest -q
python3 -B spool_plan.py examples/rush-spools.csv examples/rush-jobs.csv --force red-rush
python3 -B spool_plan.py examples/spools.csv examples/jobs.csv --force big
python3 -B spool_plan.py examples/modeled-spools.csv examples/slicer-jobs.csv --slicer-precision
python3 -B reviews/P05-probe.py
```

12 项测试通过。前三份方案与仓库相应的 forced-plan、forced-infeasible、slicer-plan JSON 逐字节相同。独立探针用 Decimal 向上取整并穷举 3⁴ 条分配，对四个指定作业逐一强制接单。固定初态 A/红有 6.5 g，B/蓝有 6.2 g。不加精度参数时含六位小数的请求退出 2。加参数后，6.400001 g 的红单需 6.5 g，迫使 first 从 A 移至 B，原蓝单延期，份数变化 [0,-1,1]，总分配增加 0.3 g。6.500001 g 的红单需 6.6 g，唯一匹配卷差 0.1 g，alternative 为 null。四次均与独立枚举的最优替代方案相符。线材用量仍为切片估计，称量和实际打印不在此次复核范围。

签署：独立工作流审查者 `/root/review_workflows`，未参与实现。
