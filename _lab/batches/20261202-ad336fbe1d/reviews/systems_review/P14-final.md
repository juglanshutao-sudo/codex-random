# P14 行集交换 · 独立终审

**结论：通过。** 初审的跨库写回问题已关闭；直接对游程端点进行交并差的实现，在下述全部 CRoaring 重开检验中得到相同成员。

署名：本批独立系统评审代理 systems_review。冻结提交 3d407e701ae2f498acafad9039b693a1f42923bc，实测副本 29 个跟踪文件与该提交 Git blob 标识全部相符。审读 rowset.py 对交换流的检查与 combine_runs 内核，以及 exchange_runs.py 和 bench_algebra.py。环境为 Linux x86-64、Python 3.12.14、PyRoaring 1.2.0 和 CRoaring v5.2.2。

- **原问题回放。** 初审的相邻游程文件在 decode 和与空集取并两个入口均退出 1，原因清楚指出接触或重叠；有效的间隔游程读写成功。回归测试还检查左右任一输入无效时既有目的文件的保留。[初审](P14.md) · [相同探针复跑](P14-final-regression.log)
- **新内核独立检验。** 对最高桶末端的 6 个整数，穷举 4096 对集合，按合法游程布局输入，调用当前产品的 decode、operation 和 encode，结果文件再由 CRoaring 开启。三种运算共 12288 次对照全部通过。另测交错游程得到 4095、4096、4097、8192 个成员，输出依阈值从数组转成位图，65536 成员的整桶并保留为游程，端点包含 uint32 最大值。[检验器](P14-final-check.py) · [原始计数及输出容器](P14-final-independent.log)
- **公开入口与性能范围。** 在干净副本运行 9 项单元测试、interop.py、exchange_runs.py、bench_algebra.py。原生输入经 CLI 运算并重新载入，交、并、差分别得到 9、92、69 个成员。基准全部九种结果 SHA-256 与项目保留的改进前记录逐一一致。在本次计时中，连续游程交、并、差中位数分别为 14.378、14.573、15.030 微秒。计时只覆盖指定的六个桶、内存中的运算以及结果构造；未据此推断磁盘吞吐。[验收及完整计时](P14-final-baseline.log)

## 从最终交付检出重放

在 Python 3.10 以上环境执行 `python3 -m pip install pyroaring==1.2.0`。使用自定义安装目录时，将该目录加入 PYTHONPATH；使用虚拟环境时，激活该环境。 在含有终审脚本的最终交付仓库运行以下命令。[重放器](replay-final.sh) 从当前检出取评审脚本，用 `git archive` 仅导出上述冻结提交的项目子树到新临时目录，再运行公开验收、初审反例和新增终审检验。源码与评审脚本分别取自对应版本。

```sh
sh _lab/batches/20261202-ad336fbe1d/reviews/systems_review/replay-final.sh P14
```
