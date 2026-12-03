# P04 独立终验 · 能量前置、倒谱误差及三抽头可辨识性

**结论：通过。** 冻结提交 `30ffe1d2889d468797a91d27114b025ea74fcb65`。V1 原输入的伪零和部分覆盖旧数据包均已关闭。V3 使用相同的有限幅度输入分别评价两种算法；另给出三个幅度点对应两个严格最小相位解的构造。两类结论现有各自的适用前提。

评审者 /root/literature，2026-12-03，批次 20261202-2c70a828，Dot 未参与。Linux x86_64、CPython 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8。私有对象库按提交树提取项目并逐文件核对 blob 摘要。

## V1 问题重放与实际产物

```sh
p=/tmp/umber-p04-literature-final
export MPLCONFIGDIR="$p/mpl" XDG_CACHE_HOME="$p/cache"
python -B experiment.py --out "$p/run" > "$p/default.json"
diff -qr "$p/run" results
python -B regression_v2.py
python -B verify.py
python -B verify_v3.py
```

默认结果包逐字节相同。合法三重根 r=.99999999 无底限运行退出 0，读出的 DC 为 1.000000015074278e−24，与按因子直接相乘一致。在生成音样和最后切换目录两个独立故障点，旧包 11 个文件均逐字节保持。该证据覆盖测试文件系统及有序错误处理；其他系统的目录替换方式见 README。

直接打开重生成的 PNG，副标题已把系数恢复偏差明确归于有限网格倒谱估计，C 图加上同一份幅度的代数对照。B 图前缀能量在末抽头相等，WAV 解码后两种版本最前两包的能量占比分别为 0.892265、0.015493。16 个成员、112 个前缀构成已知能量定理的实现验证。音样的时间伸展和同一波包卷积属于演示设计，没有推断听众的可辨识率。[MIT 最小相位与全通系统](https://ocw.mit.edu/courses/6-341-discrete-time-signal-processing-fall-2005/aa0fbb84ec39521a7a44e481c7ce0d7c_lec03.pdf)

## 从相同幅度输入比较估计器

项目自身的正式 CSV 在 r=.9999、N=256、谷底对齐时，CLI 复得倒谱截断相对系数误差 0.0195481323623、最大根模 1.02791204819；三抽头代数解误差 1.17831520663e−12、最大根模 0.999899999998。无底限的 88 种配置中有 18 个倒谱截断结果出现圆外根。

另外从已知系数直接 FFT 独立制作 CSV（和项目的根因子乘积输入有浮点末位差别），以两个实际 CLI 入口读取同一份数据。N=256、r=.9999、谷底同点与半格时，倒谱相对误差依次为 0.01954813236、0.00379164591，三抽头代数解为 5.37e−13、8.92e−14；额外的奇数网格 N=105、r=.83、偏移 .3 格，代数误差 3.98e−16。独立生成数据并未向估计器传入真值。

重放原始的三个采样点碰撞后，还用全新严格圆内的 A=[1,.15,−.21]、B=[1,−.21,.15] 做检验。两者是三点序列的循环反序，N=3 幅度差恰为 0，CLI 的 three-tap 返回 2 并说明欠定。N=4 时幅度最大差变为 0.72，由 A 的四个幅度恢复 A 的相对误差为 1.14e−16。N=5 时相对误差为 5.43e−16。三抽头代数关系需要实系数、正首项、严格最小相位及干净的完整幅度观测；奇数网格还要由自相关求 Nyquist 功率。极近重根时浮点判别式会限制可恢复精度。

已知谱因子与因果倒谱理论给出恢复条件，采样不足时的两个真值是可辨识性反例，更密的干净三抽头数据揭示的是特定估计器的有限网格误差。二者均没有给噪声录音或任意 FIR 长度的统一误差界。[Smith 的倒谱说明](https://www.dsprelated.com/freebooks/sasp/Minimum_Phase_Filter_Design.html) · [SciPy 的输入与目标定义](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.minimum_phase.html)

此次独立输入及输出在 `/tmp/umber-p04-literature-final/{independent.py,independent.txt,regression.txt,run/}`。长期数值资料见 [同输入比较](../evidence/v3/comparison.txt) 与 [欠定采样证据](../results/ambiguity.csv)。未发现影响上述研究结论的重要差距。
