# 折射首达 · Refracted Arrival

给定水平界面两侧的声源、接收器和传播速度，求单次透射的最短走时、折点和入射角，并测量用直线路径代替折射路径会多估多少走时。适用于学习几何声学与分层走时建模。该模型和历史折射焦散作品的主要差别是测量单次透射的首达及近似误差。

![慢声源侧、快接收侧的四组速度比热图。格中为直线走时多估百分比，随水平偏移和速度比增大。](evidence/penalty.png)

## 运行

核心实验要求 Python 3.10+，仅使用标准库。输入均为 SI 单位。深度与速度采用正值，数值范围为 1e-9 至 1e9。水平偏移量可为负或零，绝对值至多 1e9 米。折点坐标以声源投影为原点，角度从界面法线量起。极靠近接收器的折点坐标可能因浮点舍入与接收器坐标相同，此时应查看独立返回的 `receiver_run_m`。

```bash
python3 refracted.py --source-depth-m 500 --receiver-depth-m 500 \
  --offset-m 1500 --source-speed-mps 1500 --receiver-speed-mps 6000 --audit
python3 -m unittest -v
python3 experiment.py --output-dir results
```

使用 `--audit` 时，命令输出高精度对照并以退出状态指示核验结果。走时、角度、基线与残差均输出为 JSON，供下游处理。图表为可选步骤，使用 Matplotlib 3.10.8 生成。

```bash
python3 plot.py results/grid.csv results/penalty.png
```

## 研究结果与范围

假设 H1 在固定参数网格中获得支持。200 个试验点的直线走时惩罚中位数为 **15.01%**，范围 **2.85%–48.79%**，200 个点均超过预定的 2% 门槛。等速和垂直入射的惩罚均为零。高精度对照覆盖全部 205 组，最大归一化折点误差为 9.47e-17，最大相对走时误差为 2.00e-16，最大归一化 Snell 残差为 5.55e-17。这些数值是实测数值误差，跨平台重跑可有末位差异。

示例在 1500 m 偏移、两层各 500 m 深、速度 1500 与 6000 m/s 的条件下得到 0.58743 s；直线需要 0.75116 s，相对最短值多 27.87%。[完整示例](evidence/example.json)

走时目标严格凸，通过二分导数求唯一极小点。高精度对照直接比较候选走时，不使用 Snell 方程求根。走时惩罚为 `100 × (直线走时 − 最短走时) / 最短走时`。网格结果只支持所列条件，无法给出其他距离与速度比的概率。模型限单个平界面和单次透射，介质匀速、各向同性，且声源与接收器分居两侧。实测声学首达还可能受连续分层、散射、绕射、有限带宽及仪器噪声影响。

[预定假设、变量与验收](protocol.md) · [全部检测结果](evidence/grid.csv) · [摘要](evidence/summary.json)

## 对照参照

均实际阅读在线文档，参照程序未运行。本文的代码和确定性网格自行实现，无外部数据或参考源码引入。

- OpenStax《University Physics III》以界面法线定义角度，并说明折射满足 Snell 关系。实现采用同一角度约定，单独记录归一化残差。[Refraction](https://openstax.org/books/university-physics-volume-3/pages/1-3-refraction)
- ObsPy TauP 提供分层地球模型下的震相走时、射线路径和穿透点。借鉴把路径与走时一并输出的做法。本项目的规则只有平面双层单次透射，便于逐个高精度核对。[ObsPy TauP](https://docs.obspy.org/packages/obspy.taup.html)
- SciPy `minimize_scalar` 的文档描述一维带界最小化。在此用同类的括区思想直接比较高精度目标值，避免与导数求解器共享求根逻辑。本实现专用于已证明严格凸的走时目标。[SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.minimize_scalar.html)

## 迭代记录

| 阶段 | 目标与实质变化 | 验证与剩余工作 |
| --- | --- | --- |
| V0 | 预先固定 H1，在小样例上实现折点二分、等速和法向解析基线、高精度直接最小化。 | [测试初次失败](evidence/v0-red.txt) · [六项验证通过](evidence/v0-green.txt)。随后扩展到全网格。 |
| V1 | 增加 CLI、原始 CSV、JSON 摘要和共用色标的结果图。利用两端交换对称性，从较短的水平段求解，减轻近端的小量消减。 | [全网格核验](evidence/summary.json) · [图表](evidence/penalty.png)。待独立评审验证假设范围、数值证据和复现。 |
