# 调查员复算与完整读龄样本比较 · V1

独立评审人 `/root/fieldreview`，2026-12-03，版本 `a682d46e`。在单独项目副本从原始 CSV 运行。结论为**估计量和导出通过，建议在对外说明加入完整读龄对照，并修订入口错误反馈**。

## 公开数据的独立对照

重新下载项目所固定的 FSAdata 版本，SpotVA2.csv 的 SHA-256 为 `5ab43d709ae01d22a51b3084a19ae65fdcbbdc11c66ad74e207888fe440fb0ea`，与随项目分发的文件逐字节一致。另从 FSA（上游的另一个包）取得完整的 SpotVA1.csv，SHA-256 为 `0eef4a17f60966cc11be7c8e42428732dca2e5d5e8da7f94d86a1986f377a100`。按数值比较全长多重集合，两份均为 403 尾且完全匹配。保留的 72 个长度/年龄组合及重复数均可在完整文件中找到。两份数据未提供个体 ID，此对照只比较观察值与合计。[完整样本说明](https://search.r-project.org/CRAN/refmans/FSA/html/SpotVA1.html) [完整 CSV](https://raw.githubusercontent.com/fishR-Core-Team/FSA/master/data-raw/SpotVA1.csv) [子样本 CSV](https://raw.githubusercontent.com/fishR-Core-Team/FSAdata/2db85a9eaed25f9d13be5a3a5fde5dce0cf125c7/data-raw/SpotVA2.csv)

|年龄|0|1|2|3|4|5|
|---|---:|---:|---:|---:|---:|---:|
|SpotVA1 完整读龄尾数|25|248|58|56|15|1|
|V1 根据 SpotVA2 的期望尾数|11.7|261.1|56.3|66.8|7.1|无该年龄行|

唯一的 5 龄鱼全长 12.4 英寸。长度档全覆盖、期望合计 403，仍可能完全漏掉一个年龄类别。建议将此差异及其来源写入示例或回放，用它解释 coverage 为**具有可用键的体长档所覆盖的鱼数份额**，与所有年龄出现的概率、估计准确度为不同指标。完整读龄只作外部对照，构造年龄键时继续用收到的 72 个读龄。[FSA 年龄–体长键方法](https://fishr-core-team.github.io/FSA/articles/Age_Length_Keys.html)

## 实跑与边界

- 分别运行 `python3 v0_probe.py`、`python3 prepare_spot.py <新输入目录>`、`python3 catch_age.py <长度表> <读龄表> <新结果目录>`。真实例八个档，四种输出与归档逐字节一致。对 spec 样例复算得 1、2 龄 35、75 尾，7 尾待补读。六项单测全部通过，包括层间隔离、零尾、无读龄档及换序。
- 对已有结果目录再次运行估计程序，退出 2，四份文件的 SHA-256 均保留。对已有输入目录再次运行 `prepare_spot.py`，其两份文件也保留，但退出 1 并打印 Python 回溯。这个命令列在 README 的第一条真实数据流程中，宜对已有目录和不可写路径给出简短可操作的诊断。
- 两张表的故障定位有一处缺漏。读龄表的第 3 行以引号打开却未关闭，估计 CLI 退出 2，没有产生结果，但只报 `unexpected end of data`，无法确认两张输入中哪一张坏了。建议报告文件名及受影响的物理行。随后对合法输入重跑仍可成功。
