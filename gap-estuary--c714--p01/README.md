# 频谱缺口实验 · Gap Estuary

一天观测一次，0.73 和 0.27 周/天可以解释同一条曲线。用相同的 33 次观测预算和 32 天时间跨度，把中间的观测时刻移开整天格点，两个候选峰会怎样变化？这个命令行实验允许改日历、噪声、真频率和种子，再检查某一次误判的全部观测和两个谱。

## 运行

在本目录使用 Python 3.10+ 和 NumPy。复验使用 Python 3.12、NumPy 2.3.5。新输出目录应为空，避免覆盖已有实验。

```sh
python -m pip install -r requirements.txt
python spike.py
python estuary.py study --out runs/study
python estuary.py case --trial 8 --sigma 1.2 --out runs/failure
python estuary.py case --trial 8 --sigma 1.2 --jitter 0 --out runs/daily
python estuary.py case --trial 8 --sigma 1.2 --calendar examples/reflected/observations.csv --out runs/reopened
python -m unittest discover -s tests -v
```

先看 [失败案例](examples/reflected/case.json)。种子 714、第 8 对试验在较高噪声下把 0.73 周/天估成了 0.2775 周/天。打开 [观测记录](examples/reflected/observations.csv) 可以看到 33 个时刻与观测值。复制这份 CSV 并调整 `day` 再用 `--calendar` 输入。程序在给定日历上合成新观测，输入仅消费 `day` 列；`value` 是导出的合成信号。相同种子和试验号保持相同相位和按访问序号配对的误差。自定义日历需至少五个严格递增的有限时刻，搜索分辨率和真假峰区间应适合其跨度。

`periodogram.csv` 在 0.10 至 0.90 周/天给出 321 个模型频率的拟合功率。`window.csv` 是观测时刻本身在 0 至 1.5 周/天偏移量上的功率。检查偏移 1 附近即可看到日窗。`case.json` 中的 `band_margin` 是真峰邻域最大功率减去反射峰邻域最大功率。峰值并列且相距超过 1/跨度时，`estimate` 留空，极端候选记录在 `best_low` 与 `best_high`。

## 检查已有的观测值

`diagnose.py` 直接读取已有 `day,value`，给两个指定频率分别拟合常数与正余弦，保留每次观测的预测和残差。默认比较 .27 与 .73。下例比较试验 8 的全局最高峰与注入真值，即使没有真值标签也可做相同的两个模型比较。该诊断采用固定频率网格，日历跨度限于 100 天内，以保证每个逆跨度至少约四个网格间隔。

```sh
python diagnose.py examples/reflected/observations.csv --pair .2775 .73 --out runs/diagnosis
```

频率 .2775 的残差平方和为 31.833，.73 的为 32.719。两条模型曲线解释的方差分别约为 32.0% 和 30.1%；单次数据的微小拟合优势无法证明哪个频率产生了观测。[模型对照](examples/diagnosed/comparison.json) · [逐次残差](examples/diagnosed/fits.csv)

输入值带有较大的恒定基线时，诊断先减去第一条观测值，再中心化并拟合。`comparison.json` 的 `value_origin` 保存该原点；`fits.csv` 的 `fit_a_minus_origin`、`fit_b_minus_origin` 保存各模型相对于原点的预测。绝对预测的最后几位受浮点间距限制，残差列直接来自小量拟合，可用于核对残差平方和。[大截距回归数据](evidence/large-intercept.json)

![Trial 8 periodogram shows the reflected and injected peaks; the sampling window has power 0.416 at one cycle per day.](examples/diagnosed/alias.png)

上图和独立参考计算为可选复验，核心命令只依赖 NumPy。测试过的参考工具为 SciPy 1.17.0 与 Matplotlib 3.10.8。

```sh
python -m pip install 'scipy>=1.15' 'matplotlib>=3.8'
python verify_reference.py
python plot_case.py --out runs/alias.png
```

## 注册实验结论

**在声明范围内获得支持。** 真频率 0.73、噪声标准差 0.45 时，64 对试验中日采样全部存在无法区分的远距并列峰。±0.25 天日历在 64 次中均定位到真频率的 1/32 周/天邻域。命中率的 Wilson 95% 区间为 [0.943, 1.000]。配对命中率之差为 1.000；该样本中每对差值都是 1，配对自助区间退化为 [1,1]，无法刻画未观测的失败概率。[预先规定的假设与阈值](docs/preregistration.md) · [主结果](evidence/study/primary.json)

| 真频率 | 噪声标准差 | 最大抖动（天） | 命中 | 远距并列 | 选中日反射 | 其他误判 |
|---:|---:|---:|---:|---:|---:|---:|
| .7300 | .45 | 0 | 0 | 64 | 0 | 0 |
| .7300 | .45 | .005 | 34 | 0 | 30 | 0 |
| .7300 | .45 | .25 | 64 | 0 | 0 | 0 |
| .7300 | 1.20 | .25 | 42 | 0 | 5 | 17 |
| .7271 | 1.20 | .25 | 40 | 0 | 5 | 19 |

弱抖动打破了精确并列，却常让噪声决定胜者。在 .73、.45 的组合中，±.005 天日历的平均日窗功率为 .9997，±.25 天时降至 .4459。较高噪声下即使有较大抖动也会选择假峰。试验 4（真频 .7271、噪声 1.2、大抖动）中真频带得分超过反射频带，全局峰却落在第三处 .2375。可用 `case --trial 4 --truth .7271 --sigma 1.2` 加输出目录复现。[12 组汇总](evidence/study/conditions.csv) · [768 条原始试验结果](evidence/study/trials.csv)

## 方法、边界和交付

日历在整数天上时，f 和 1−f 的正弦、余弦张成相同子空间，删除部分整天访问也保留这种性质。每个频率都单独拟合常数和正余弦，采用中心化基函数的奇异值分解，使精确日采样在 0.5 周/天处降秩。输入时间单位为天，表中的估计误差单位为周/天。种子、试验号、日历、噪声和真值定义每次模拟；改变试验次数或种子会在主结果中标为未注册运行。

本项目服务于教学和采样设计研究，采用单频、独立同方差高斯误差和理想瞬时测量。研究未知量是给定预算与噪声下的恢复率和误判类型。真实可观测窗口、其他谐波、红噪声和参数显著性均需额外模型。负责人为 `/root/p01`，项目编号 `20261201-c7149f02-P01`。[三个参照及适用边界](docs/references.md) · [迭代与验收记录](docs/iterations.md)

[独立审查、反例与复验记录](docs/independent-review/README.md)
