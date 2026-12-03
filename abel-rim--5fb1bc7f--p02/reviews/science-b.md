# 方法与实现独立评审 B

## V1 · fc129f15212868cc8a62c14478cbcb747a62968f

**登记网格支持两项假设，自定义窄壳观测生成需要修正。** 从冻结目录运行单元测试、整套 study，以及 6 组公开 synth / invert 往返。H1 的配对 RMSE 变化在 32、64 格分别为 −0.0829590、−0.1093132，每组各 20/20 改善。H2 中两网格的基线和强正则分辨率均为 20/20 与 0/20。各方法接收同一 y；真值是连续高斯的格内平均，回代与惩罚重建均在同一粗网格。判峰使用真峰位置附近的匹配窗，因此分辨率属于已知候选位置的任务。

**反例。** 32 格单壳，中心在格中点，无噪声。另以视线坐标 s 直接积分 2∫exp[−(√(b²+s²)−c)²/(2σ²)] ds，并在各高斯等值位置显式分段。固定每格 32 个细环的中点法，在宽度 0.65 和 1.35 格时各射线最大绝对误差分别为真峰的 0.0884% 与 0.0324%。宽度降到 0.03、0.01、0.001 格时，峰值分别低估 4.70%、51.60%、约 100%。0.01 格时，导出的峰为 0.0187341，对应连续高斯应为 0.0387088。此时回代的投影残差小于 3×10⁻¹⁹，无法发现生成器已丢失一半信号。命令接受上述正宽度并成功退出。

**验收。** 让用户在生成时得到经过验证的数值精度，或由程序明确拒绝超出验证精度的输入。对 0.65、0.12、0.03、0.01、0.001 格的离线无噪单壳，成功返回的观测与独立光程积分的逐射线最大差不超过真峰的 1%，拒绝时说明可计算范围。另复验双壳和两个登记网格，以核实改善未改变主结论。

复跑环境为 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。从仓库根目录执行以下命令。

```sh
project=abel-rim--5fb1bc7f--p02
checkout=$(mktemp -d)
tree=$(git rev-parse 'fc129f15212868cc8a62c14478cbcb747a62968f:abel-rim--5fb1bc7f--p02')
git archive "$tree" | tar -x -C "$checkout"
probe="$PWD/$project/reviews/science-b-evidence/probe-v1.py"
(cd "$checkout" && OPENBLAS_NUM_THREADS=1 python "$probe")
```

[独立积分与复现实验](science-b-evidence/probe-v1.py) · [命令及逐宽度实测](science-b-evidence/run-v1.txt)


## V3 最终复验 · 65b2d1e79a074bc9c7a95bbf8e51911f43ba3830

**通过，V1 窄壳投影失真的问题已闭合。** 原独立视线积分脚本在同一 32 格单壳上重跑，0.01 格的峰值相对误差从 −51.60% 降至 −0.002106%，0.001 格从约 −100% 降至 −0.0021065%。两项预注册假设再次通过。按新实现说明，逐层单调上下界同时覆盖峰及尾部，分母使用峰值下界。另用公开 CLI，向 17、32、64 格投影器输入五种窄、宽双壳，包含相隔 56 格的 0.001 格壳和相距 2 格的 0.01 格壳。独立连续积分的逐射线最大误差均低于程序报告的上界，五个上界介于 0.2975% 至 0.7102%，均低于承诺的 0.9%。手工构造两座单位高峰，谷值 0.8000、0.8001、0.7000 时，诊断分别为 resolved、shallow_valley、resolved，峰对和谷位置均正确。登记假设与用户自定义观测生成均通过本轮核验。

从仓库根运行，取本节 SHA 对应的项目树。

```sh
project=abel-rim--5fb1bc7f--p02
sha=65b2d1e79a074bc9c7a95bbf8e51911f43ba3830
checkout=$(mktemp -d)
git archive "$(git rev-parse "$sha:$project")" | tar -x -C "$checkout"
probes="$PWD/$project/reviews/science-b-evidence"
(cd "$checkout" && OPENBLAS_NUM_THREADS=1 python "$probes/probe-v1.py" && OPENBLAS_NUM_THREADS=1 python "$probes/probe-v3.py")
```

[原独立实验在 V3 的输出](science-b-evidence/v1-probe-on-v3.txt) · [新增独立实验脚本](science-b-evidence/probe-v3.py) · [新增实验输出](science-b-evidence/run-v3.txt)
