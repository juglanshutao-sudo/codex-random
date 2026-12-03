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

## V2 · 修订原表释读、发布竞争及多行标签

独立实查在 V1 指出 F22 的问号列位有误、合法多行地层会拆开控制台报告、并发创建空目标会被旧版改名覆盖。负责人重新渲染附录 4 第 33 个 PDF 页面，从彩色格线读到 F22/F48D 的 EVE 为 2，问号位于 Diam. 栏；F22/DJ 的问号在 Comments 栏。校正源行、测试和对外说明。复制三项评审反例后，旧代码在三项上失败。[修前原始输出](evidence/v2-before.txt)

逐项修正后，CSV 标识限单行，来源备注可含换行；发布使用操作系统的单步排他重命名。在 Linux 本地文件系统实跑 16,000 批，观测到暂存 records.csv 后由另一进程抢先建立同名空目录，原目标 inode 与内容均保留，程序退出 2。本轮尚待把已测/未载混合组分拆到克重层面。[11 项测试](evidence/v2-tests.txt) · [两进程实测](evidence/v2-race.txt)

```sh
python3 -B -m unittest discover -s tests -v
python3 experiments/publish_race.py
```

## V3 · 按口沿状态回查重量，逐地层复核

补全每一分组中各状态的片数、重量和 EVE，并保留源记录起止行。F22 的两个批次各有 1 g，分别归入已测与未载。F07 的两批共 12 片、18 g 均未载。将原报告表 6 独立转录的四行地层合计与附录 4 输入的分组输出逐行核对，16 片、42 g、0.11 全场 EVE 均还原。组内重量百分比只说明该批实物如何分布。

```sh
python3 -B -m unittest discover -s tests -v
python3 experiments/check_demo.py
python3 experiments/publish_race.py
```

[13 项测试](evidence/v3-tests.txt) · [5 套演示共 35 个文件的逐字节复算](evidence/v3-demo.txt) · [最终版并发复测](evidence/v3-race.txt)。V2、V3 的平台实测为 Linux。等待独立终审。
