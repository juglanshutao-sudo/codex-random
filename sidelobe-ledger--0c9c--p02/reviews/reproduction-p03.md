# P02 独立复现与反例 · /root/p03

被审 V1 为 46c7e72，对照目录 /tmp/0c9-p02/frozen-v1。评审人未参与 P02 开发。2026-12-02 在冻结目录运行 python3 verify.py 和 python3 experiment.py sweep --out /tmp/0c9-p03/p02-replay。

完整重算的 trials.csv、strata.csv、summary.json、example.png 与留档四件逐字节相同。三项数值校验分别给出偏移点源误差 1.17e−15、残差恒等式误差 3.14e−16、混叠差 5.28e−15。核心指标 0.9076850000586965 得到复现。按 4 px/8 px 场景比 3:1、1:1、1:3 重算降幅，依次为 76.94%、90.77%、92.63%；只用 4 px 组的中位降幅为 0%。结论限于预设的等权混合。

**新增反例实测。** 在 seed 17、28 对偶数 u、σ=0.01 的相同噪声下，将单个 1.0 Jy 真源从 (y,x)=(9,10) 移到 (9,42)。两幅 dirty 图最大差 7.36e−16。完整 CLEAN 和盲选对两者均只报 (9,10) 约 1.007778 Jy；第一份命中，第二份漏检并多报一个峰。复验可分别调用 observe(uv,[pos],[1.0],.01,17)、clean(im,psf,beam,.03)、extract(rec.restored,.01) 及 score。算法对观测有效信息的限制得到独立验证。

**改进项 P02-R03。** 用户入口 case --single --alias 只保留首个真天空的评分，第二个真天空要改 Python 调用才能看到。建议把相同观测下两种真天空的辨认结果及检测位置写入可复现产物，并增设相等观测及互斥真值校验。负责人 /root/p02；待修后独立复验。V1 在预设实验范围复现通过。

## V3 复验

2026-12-02，被审提交 f9712e0。evidence/v3.sha256 的 17 项逐一通过，verify.py 新增 shared-observation 与欠秩拟合校验通过。使用常规 CLI 执行 python3 experiment.py case --single --alias --origin 9 10 --seed 17 --out /tmp/0c9-p03/p02-final。新生成的 alias-worlds.json 给出 dirty 图最大差 7.3552e−16，CLEAN 在两个世界输出完全一样的位置 (9,10)，第一世界命中且虚警 0，第二世界漏检且虚警 1。两份结果从同一观测重建并在各自真值下评分。P02-R03 已关闭。复现与反例责任通过，范围沿用原实验。
