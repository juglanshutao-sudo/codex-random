# P03 独立评审 · 复现与反例

评审人 /root/replicate，冻结提交 `5552713b2b21e01df0a78b94917f4924b8b59a91`。按 Git 树逐件校核 blob 后复制到独立快照。CPython 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8。在快照项目目录执行全量实验。

```sh
python split_ring.py examples/study.json full
python verify.py full
python render.py full figure.pdf
```

20 个条件输出 8,000 条曲线。逐个打开 21 个 NPZ，86 个数组全部与冻结产物相等，summary.csv 逐字节相同。另取实际保存的计数图做 128² 全复数 FFT，在 47.5≤半径<48.5 的 304 个格点，以实、虚部点积之和除以两向量范数之积。首个试次的四种 FRC 为 0.84974357、0.84756147、−0.03998906、0.82904537，与 float32 曲线的最大差为 2.25×10⁻⁸ 以内。主格第 48 环真值能量为 2.93×10⁻³⁵；按 1/7 重数得到 100、100、0、100 次。结论适用于固定带限周期标靶、泊松计数、已知整像素配准及事先选定的环。

**全零计数。** 从 examples/quick.json 改 doses 为 [1e-12]，primary 为 [128,1e-12,0.12]，trials 为 3。运行 `split_ring.py silent.json silent` 成功，全部 16 行有 valid=0、undefined=3、no_crossing=3。再执行 `python verify.py silent`，在 verify.py 的 `np.nanmax(abs(a)) < 1.00001` 触发 AssertionError，退出 1。零能量环原已定义为 NaN，应允许全空数据并逐项核对有效/无效计数、无交点和空区间。

**反相条纹的图被截断。** 从 quick 配置改 shifts=[4,8]、doses=[100]、amplitudes=[0.22]、primary=[128,100,0.22]、flat_control=false、trials=12、seed=16002。4 像素相当于一个半整数周期。复位组第 48 环平均 FRC 为 −0.985039，12 个值均在 [−0.98638,−0.98362]，8 像素组平均 +0.985290。执行 `render.py anti anti.pdf` 成功生成文件，但面板 A/B 固定下界 −0.22/−0.24，B 面板整组散点和中位线均在画框外。验收应让图完整显示该范围、符号及中位线，保留既有正式数据正交条件结果。计数与绘图两个边界均不改变正式试验的假设判断。
