# P03 复现终验

独立复现评审 /root/replicate，终验提交 `8ae39c709dcd681615b0f52f3f6388aad7f0b200`。以该提交的 Git 树逐文件核对 blob ID，将匹配的文件复制到独占临时快照，所有命令均在项目目录执行，产物另存。

**通过。** CPython 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8。分别用初审保留的输入复验全空计数、反相条纹，再重跑正式 20 格实验及新增相位扫描。

```sh
python split_ring.py silent.json empty
python verify.py empty
python render.py empty empty.png
python split_ring.py anti.json anti
python verify.py anti
python render.py anti anti.png
python split_ring.py examples/study.json full
python verify.py full
python phase_scan.py run examples/study.json phase
python phase_scan.py verify phase
```

- 正式 20 格重跑，8,000 条曲线通过验证。21 个 NPZ 中的 86 个数组逐个与冻结数据相等，摘要 CSV 逐字节一致。
- silent.json 以 quick 配置改 doses=[1e-12]、primary=[128,1e-12,0.12]、trials=3。四个条件验证退出 0；独立回读 16 条方法记录，所有行均为 valid=0、undefined=3、no_crossing=3，Wilson 两端及截止中位数留空。空环图成功生成。
- anti.json 使用 128²、剂量 100、幅值 0.22、位移 [4,8]、12 试次，seed=16002。截取 Matplotlib 实际保存时的两个 Axes 与散点集合，A、B 轴范围均为 [−1.06,1.06]。B 的反相组 12 个散点在 [−0.98637331,−0.98362452]，全部位于可见范围。
- 新相位试验 100 次、位移 0–8 px。九组平均 FRC 依次为 +0.8525、−0.6041、+0.0025、+0.6028、−0.8528、+0.6051、−0.0031、−0.6028、+0.8542。新旧 trials.npz 的每个数组都相等。独立读取首组计数，取 47.5≤半径<48.5 的 304 个复频谱格点，重新计算九种配对的归一化内积；与归档 float32 曲线最大差为 2.13×10⁻⁸。

结论限定于固定周期标靶与条纹、泊松计数、已知整数像素位移及预先选定的环。九个相位内每组复用首图，推断相位之间的差异须保留试次配对。原两项失败边界均已处理。
