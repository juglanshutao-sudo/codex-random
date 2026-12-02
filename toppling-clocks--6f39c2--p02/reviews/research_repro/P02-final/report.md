# P02 V3 最终独立复验

审查者 /root/research_repro，责任人 /root/p02。最终代码 3889ed46cfcc33b531b650cc5fd482b58b8cf408。Linux x86_64，CPython 3.12.14，统计校验 SciPy 1.17.0。18 个归档文件均与 Git blob 相符，逐文件 SHA-256 清单摘要 c868cf24dd2b167a3292e0a44392e1ff0b34968bd93750d281fb691d774f2dcb。

V1 的有符号种子重合已解决。运行 study.py --sizes 5 --samples 32 --seeds -17 17，明确退出 2；同条件 0 17 正常运行 64 对。12 项测试通过。重新运行 python -B study.py --out /tmp/review-research_repro/P02-final/reproduction.json.gz 得到与原登记实验相同的 1,152 对和同一压缩字节摘要 c4a211172694f7256c78a9d8f9a1c0cd009f579c581debde8a8284f8c4e7f733。python -B equilibrium.py 亦与新增数据逐字节相同，SHA-256 为 53804bf9b292c9205217d837e60a876d42f046fdc7762e61be1f2e1c4627f1ba。

独立执行 OPENBLAS_NUM_THREADS=1 python -B /tmp/review-research_repro/P02-final/challenge.py "$PWD"（项目目录）。从稳定高度向前同步燃烧，为每个格构造所选父边；与提交代码的反向映射逐盘互逆。1×1 四个高度精确对应四条带标签的汇点边，2×2 有 192 个不同树与再生盘；3×3 全部 262,144 个稳定盘中共有 100,352 个可燃烧，每一盘的正向树都不同，再反演均回复原盘。以固定试验种子 20261202 重取 38,400 棵 2×2 树，覆盖全部 192 类，对均匀期望的 Pearson χ²=176.45（191 自由度，p=0.7673）。该统计检验仅作抽样实现的补充检查。

另写即时擦环的 Wilson 遍历、从汇点出发的分层反演及冻结活跃集的指标计数，从同种子重建全部 1,536 个平衡样本；每个样本的前向燃烧重新得到原有向树。逐尺寸复得所有分类和逆序方向：7 为 1/55，11 为 0/56，15 为 2/61。仅边长 15 跨过 2% 门槛。正式实验和附加平衡实验的逆序频率与说明相符。

**最终处置：V1 故障关闭，V3 通过。** 在已明示的有限实验范围内，支持无保留通过。研究未给出总体逆序率保证，论文级总体推断不是该登记判据。全部命令输出及独立脚本见 /tmp/review-research_repro/P02-final/。
