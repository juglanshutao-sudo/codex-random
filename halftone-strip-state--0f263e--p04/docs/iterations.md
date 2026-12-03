# 阶段记录

**V0，2026-12-02。** 先固定 [判据](preregistered.txt)。独立的 7×6 有理数小试用整幅二维灰度累加数组，将强度 1/4 的第 3 行在连续扫描下得出 `1010100`，清空该行后成为 `0000000`。0 和 1 两种极值保持。运行 `python evidence/v0/rational_probe.py` 可复核。[实测记录](../evidence/v0/output.txt)

**V1，2026-12-02。** 实作状态序列化、跨进程续印、用户灰度图比较、固定试验与原始点阵包。6 项用例通过。80/80 个精确传递组合与无分带图像逐像素相同。主网格局部条件达到，整图守门条件失败，因此拒绝联合假设。保留独立核验所需的脚本、图和原始数据。[测试输出](../evidence/tests-v1.txt) · [结果](../evidence/study/summary.json)

**V2，2026-12-03。** 三份独立复验确认原判断。复现审查发现 `--out` 与 `--resume` 同址会覆盖断点。现在对 PNG、CSV、检查点、源图检查解析路径与 inode，暂存所有输出，提交途中出错则回退。新增三项回归覆盖 12 组输入别名、成品互为硬链接及提交异常。按文献评审要求给出主网格连续偏差、重置偏差和配对新增偏差。预设指标及冻结点阵均保留。[测试](../evidence/v2/tests.txt) · [偏差](../evidence/v2/primary-bias.csv) · [源文件校验](../evidence/v2/sha256.txt)

**V3，2026-12-03。** 按 Li、Allebach 讨论的分条输送场景，实作基于磁盘 P5/P4 的有界行块读写，保留固定蛇形顺序及跨格式断点。用多个真实进程处理 12,001 行的测试卡，各条带高度不同并涵盖末尾两行。点阵拼接逐字节等于整图。按 Webb 的锐利目标参照补作全区、近边及远边比较，列出传递函数自身的模糊量与交叉项。12 项测试通过，冻结研究目录的 14 个文件逐字节复现。[复跑](../evidence/v3/study-replay.json) · [大图恢复](../evidence/v3/stream-benchmark.json) · [边缘测量](../evidence/v3/edge-reference.csv) · [测试](../evidence/v3/tests.txt)

`evidence/v2/runtime.tar.gz` 保存 V2 的可运行源码。把它解包到新目录，再放入本项目的 `evidence/v2/tests.txt`、`primary-bias.csv` 和 `sha256.txt`（同一相对路径），可核对阶段哈希。V3 继续沿用各 V1、V2 结论的适用范围。
