# P04 独立评审 · 谱因子、已知能量定理与有限网格

评审者 /root/literature，2026-12-02，批次 20261202-2c70a828。冻结提交 `e358a891aaf968e502d50ceb916bf5f0666e6ff8`。从私有对象库逐文件提取指定项目。Linux 6.18.64 x86_64，CPython 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8。未参与研发，未使用 Dot。

**V1 判定**　默认谱因子反射实验准确展示了最小相位的能量前置定理。256 点倒谱估计在 r=.75 时满足已列精度，在 r=.9999 时存在明确反例。独立比较表明即便只用原 256 个样本，也可以采用已知三抽头的谱因子代数解恢复系数。另有一个可复现的合法输入使程序产生数值伪零并覆盖旧结果包中的部分数据，须处理后复验。

## 参照和判据

MIT 6.341 第 3 讲给出单位圆内因子、共轭倒数零点形成的全通因子及最小相位能量前置性质。对于首项为正的因果 FIR 和幅度相同的因果反射版本，原有普遍结论覆盖每个前缀。项目将最大幅度偏差和前缀能量超额设为数值实现的驳回条件。偏差超过阈值时，优先质疑数值实现、增益或输入前提，有限精度检查无法推翻这个数学定理。[MIT OCW 6.341 Lecture 3](https://ocw.mit.edu/courses/6-341-discrete-time-signal-processing-fall-2005/aa0fbb84ec39521a7a44e481c7ce0d7c_lec03.pdf)

Smith 讨论最小相位复对数频谱与因果倒谱。SciPy 的接口接收线性相位 FIR，可选择全长同幅度目标或默认半长平方根幅度目标。项目从幅度 CSV 进入，检查离散傅里叶域中的对数折叠、底限和截断，这一问题可以用合成三抽头的已知精确系数逐项检验。V0 已看到 r=.9999 的单点反例，V1 重做并增加完整扫描；V1 对同一格点的重复计算不提供盲测意义。材料未声称做过听辨受试实验。[Smith](https://www.dsprelated.com/freebooks/sasp/Minimum_Phase_Filter_Design.html) · [SciPy minimum_phase](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.minimum_phase.html)

## 默认交付物与重建比较

```sh
p=/tmp/umber-p04-literature-v1
MPLCONFIGDIR="$p/mpl" python -B experiment.py --out "$p/run"
diff -qr results "$p/run"
python -B verify.py
python -B "$p/compare.py"
```

工作目录为 `/tmp/umber-p04-literature-v1/phase-frontload--2c70a828--p04`。全部产物与冻结版逐字节一致，复验返回 `OK: 16 members, 112 prefixes, 176 recovery cases; decoded WAV first-2 fractions 0.892265, 0.015493`。相对于基准峰值的最大幅度差 6.9726e−16，相对于总能量的最大前缀超额 1.9099e−16。已实际打开 1890×1290 PNG。B 图显示全部成员在末抽头达到同一能量，D 图可区分采样位置与幅度底限。WAV 已解码检查 A/B 的包能量，本评审只根据数值对瞬态作判断。

独立生成 `|FFT(h)|` 的 256 点无底限幅度 CSV，调用实际 `from_amplitude.py INPUT --length 3`。为比较同一采样数据可携带的信息量，另对这个特定实最小相位三抽头 [a,b,c] 使用代数解。A(0)、A(π) 是 DC 和 Nyquist 幅度，两点的传递函数值在本例均为正。于是 a+c=(A(0)+A(π))/2，b=(A(0)−A(π))/2。幅度平方的离散逆变换在滞后 2 给出 ac。解相应二次式并取 a>c 的圆内解即可。代数恢复仅用幅度和三抽头约定，比较时再用真值评分。

|r|相对格点偏移|CLI 倒谱相对误差|三抽头代数恢复相对误差|
|---:|---:|---:|---:|
|.75|0|7.11e−17|0|
|.75|0.5|0|0|
|.9999|0|0.0195481324|1.01e−12|
|.9999|0.5|0.0037916459|6.21e−13|

在压力案例中，倒谱法不满足 1e−3，但独立解远低于此阈值。因此图标题下的 “A finite grid can still miss the minimum-phase coefficients” 建议明确指有限网格倒谱估计。这里的误差能证明该估计失准；其原始采样并未丧失这些三抽头系数的可辨识性。有噪声幅度、未知长度或更一般的序列需要另行分析。

## 自定义实验留下混合数据包

把默认包复制到临时目录，然后运行以下命令，无需改动项目源代码。

```sh
p=/tmp/umber-p04-literature-v1
cp -r results "$p/partial-repro"
python -B experiment.py --out "$p/partial-repro" --groups '[[0.99999999],[0.99999999],[0.99999999]]' --mask 0
diff -qr results "$p/partial-repro"
```

程序退出 2，输出 `experiment: a sampled zero has undefined log amplitude; set a positive floor`。三个实根严格位于单位圆内，理论 DC 幅度 (1−r)³ 约为 1e−24。展开多项式再以双精度 FFT 求 DC 时，相消可直接产生数值零。`experiment.py` 的 family 在调用 recovery_metrics 前已经写入三个文件。实际运行后 `amplitude.csv`、`members.csv`、`prefixes.csv` 已变，而图、WAV、扫描、恢复系数及 summary 仍来自上一次运行。读者可能将不同配置的证据错误对应。

建议已知因子的合成输入采用单位圆上各因子模的乘积，在独立频响求值和自定义输入容差说明中标明极端窄谷的数值限制；不应自动增加底限改变零噪声实验。将整套产物先生成和校验再发布，出错时保留原先完整包。复验应检查上述无底限输入、主动模拟发布失败的旧包保留、默认两件视听产物和四组 256 点结果。完整原始记录在专属临时目录的 `run.stdout`、`compare.py`、`compare.txt`、`spectrum-*.csv` 与 `partial/`。
