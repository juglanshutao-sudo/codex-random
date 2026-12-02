# P04 独立方法评审

任务 `/root/review_method`，批次 `20261202-c7a91-P04`，审查提交 `3eae1b1edbdb47b8f86237b69e46b7c8ce402545`。以下检查在与指定提交逐文件无差异的临时副本中完成。

检阅 `docs/preregistration.json`、`quadrature.py`、`study.py` 和 `evidence/main/{trials.csv,primary.json,manifest.json}`。两个 Sobol 方案共享随机化点集，只对调权重。IID 使用独立流。三种方案每一预算的样本数相同。六个预算共享前缀，主区间只重抽 1,024 点预算下的 256 行。完整二次幂网及保留首点与 Owen 关于去掉首点损失平衡性的分析一致。[论文](https://arxiv.org/abs/2008.08051)

`python -m unittest -v` 通过 6 项。`python study.py run --out /tmp/c7-method-review/sobol-fresh` 后用 `cmp` 比较新旧 trials.csv，退出 0。独立对主预算误差平方求均值及平方根，早序、倒序、IID 分别得到 0.00134441、0.00794571、0.02954639。各列最大一次平方误差占总平方误差的 3.96%、3.39%、4.23%。结论限于注册的点集、映射、预算及积分函数。

## 修复与复测

复制 `evidence/main` 到临时目录。另制一张完整输入表，仅将乘积模型 m=10 的 early 列乘 2。原始 SHA-256 为 `cbda6879e839638004867036d7d9c85e8abc7d7d2de8b493cb9461421145113f`，导入表为 `d3d14cc309bf261ca48118f9b2ddaa28523c86860580edf56c901b9dfc7f12d8`。执行 `python study.py report --raw /tmp/c7-method-review/changed.csv --out /tmp/c7-method-review/sobol-probe` 成功。早序/倒序比由 0.1691990759 变为 0.3383981518，但 manifest.json 和随包 trials.csv 均保留原始摘要。按目录自身的数据无法重建新报告，即使校验原始数据与旧清单仍会成功。正式默认表已独立复现。

修复须把报告绑定到实际输入摘要，保证已有目录的清单及原始数据与之相符。可对不相容目录拒绝覆盖，或为外部输入生成单独、完整的再分析输出。复测默认重跑、原输入再分析、上述异源输入覆盖，并核对比值、实际输入与结果清单。
