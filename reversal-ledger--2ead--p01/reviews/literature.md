# P01 独立评审 · 研究问题与已有工作

2026-12-03 UTC，评审者 `/root/research_lit`，Linux / CPython 3.12.14。审查对象为立项书 P01 和 V1。文件 SHA-256 为 `ledger.py aeaea2a6ef47cd1577793f2bf35f69df3612b938d7de8fa83a40e9a4e976133a`、`campaign.py 0d43bfea8d71ad257c1e800b30cf2b20f2fb5da8a9e83edc845ee6381c7aaf0f`、`README.md 93b4e42590eafd805f8f7724ed0d7b1fab461de189b617d50f4696bee6b5d195`。评审者没有参与待审项目的开发。

### 文献、假设和参照

电池论文用一阶反转支识别离散 Everett 函数，有实测电压与电荷状态。P01 采用该识别思路，在给定阈值的独立二态模型上检验精确性。Hu 等 §2.1 给出正饱和、下降、再上升测量的顺序和相邻曲线的混合导数估计。Heslop 等讨论连续导数估计的噪声放大和平滑。P01 的单点扰动考察离散质量，未测物理材料，也没有比较文献的平滑算法。三篇原文与上述用途相符。[电池反转支](https://doi.org/10.1016/j.est.2015.09.004) · [Hu 等 §2.1](https://doi.org/10.1002/2017JB015195) · [Heslop 等](https://doi.org/10.1029/2020JB020418)

按 `ledger.py` 的开关和边界约定，尾和相邻行列相减后仅余给定单元。对路径按最后一次触及阈值定态，每个继电元的真值可线性叠加。完整无噪声网格上可精确复原任意网格驱动，这个推论有代数根据。固定实验里同一场强 2 在 shallow 第 2 步给出 0，在 nested 第 4 步给出 −4，在 plateau 第 0 步给出 2，步编号从 0 开始。这是记忆对照的直接证据。

### 独立运行

从项目目录执行以下命令，两个文件比较均以 0 退出。

```sh
python -B campaign.py /tmp/2ead-lit-p01
diff -qr evidence/v1 /tmp/2ead-lit-p01
python -B stages/v0_spike.py > /tmp/2ead-lit-p01-v0.json
cmp /tmp/2ead-lit-p01-v0.json evidence/v0.json
```

六个单位继电元的 1,152 个输出全部精确。完整、缺点、两个扰动条件依次有 24、21、24、24 个可比较时刻，模型最大误差为 0、0、6、6。合成样本只在这四种预设条件上比较基线。[逐次输出](../evidence/v1/) · [V0 枚举](../evidence/v0.json)

### 发现 P01-L1 · 缺测与非负质量的可辨识性

`analyze` 返回的 `needs` 检查有符号线性差分所依赖的缺测量。非负可行解有时能给出更强的识别。下列已运行的独立案例可直接复核。

```sh
python -B - <<'PY2'
from ledger import analyze
case = {'grid':[0,1,2,3], 'weights':[[0,1,2]], 'drop':[[1,2]], 'paths':{'p':[1,2]}}
r = analyze(case)
print([c['estimate'] for c in r['cells']], r['steps'][-1]['predicted'])
PY2
```

此版本输出 `[2, None, None, None, None, 0] None`。独立标定的总质量为 2，第一格已恢复 2，因此所有其他非负格必须为零。最后一个时刻的输出必为 2。影响在于读者可能将差分所缺读数理解为任何非负模型都缺少足够证据。由 P01 负责人明确指出 `unknown/needs` 描述无非负约束的直接差分，给出这一边界例子或实现另行标明的约束识别，然后复验。固定实验的数值结论仍成立。研究判断为完整无噪声主张在声明范围内获得支持，缺测的一般解读待上述限定。

### V3 独立复验 · P01-L1 已关闭

复验实际文件 SHA-256 为 `ledger.py f6f74edd7b1865915d5a4a6f455baa96d4c971c5b9fe0e5cb80f4eb1619b84c3`、`README.md fb5ce1d04475d7f8c55c2c9ed4e080143cf67d8778be351fceee66a3fc5c471c`。已逐行核查单自由尾和的仿射区间计算，再从 CLI 运行并比较证据。

```sh
python -B ledger.py examples/one-hole.json --nonnegative --output /tmp/2ead-lit-p01-v3.json
cmp /tmp/2ead-lit-p01-v3.json evidence/v3/one-hole.json
```

两个命令成功。旧反例缺失尾和范围为 [0,0]，六格的非负范围依次是 [2,2] 和五个 [0,0]，最后一个时刻的范围为 [2,2]。再以 `analyze(case, True)` 读取原来的 nested 输入并删除 (1,3)，得到尾和 [10,12]。三个原来缺预测的时刻分别得到 [−2,2]、[−4,0]、[−2,2]，逐步真值均在返回区间内。将缺点改为该读数加 6，约束判定为不可行。README 已说明默认输出是带符号线性差分，明确一维区间法的适用条件。评审者确认研究问题及文献责任下的结论为**在声明范围内获得支持**。[复验证据](../evidence/v3/one-hole.json)
