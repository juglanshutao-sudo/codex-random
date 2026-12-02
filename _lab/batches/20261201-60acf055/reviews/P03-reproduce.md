# P03 · 复现与反例审查

审查任务 `/root/reproduce`，作者 `/root/p03`。V1 冻结提交 `030ebb8c6b3ad998444c30a5ae6b443a47b404a0`。核对跨姿态重复实验、独立几何基准、反例计数、旋转端点。运行环境 CPython 3.12.14；审查用 NumPy 2.3.5、SciPy 1.17.0。

## 独立计量与重放

```bash
cd /workspace/review60/V1-P03
d=/tmp/review-60-reproduce-P03
python3 -B gauge.py sweep examples/study.json "$d/study"
diff -qr evidence/study "$d/study"
python3 -B analyze.py "$d/study"
python3 -B "$d/probe.py" "$d/study"
```

所有五个数据文件逐字节相同。独立程序在留有多圈背景的大方形网格用数组逐点判界，对平移一个像素后的布尔矩阵逐项比较，分别计四个方向的异或总数；椭圆真值取 4a·scipy.special.ellipe(1−(b/a)²)。1,920 个掩模的像素数和全部 7,680 项方向计数一致，三种周长估计的绝对差小于 10⁻¹²，参考周长最大绝对差 1.43×10⁻¹⁴。独立确认逐样本强假设有 462 个反例，最大反转差 6.85361 个百分点。预设中等分辨率两种长宽比的合取假设均成立。

## P03-R1 · 接近零的合法负角崩溃

```bash
python3 -B gauge.py measure ellipse --width 32 --height 8 --angle=-1e-16
```

退出 1 并抛出 `IndexError: tuple index out of range`。对这个有限角度 Python 的 `angle % 360` 舍入为 360.0，从而得到不存在的象限 4。输入可来自旋转测量的近零误差，单次测量和扫描共用同一旋转函数。建议在象限选择时处理取模舍入到 360 的情形，以单次及 JSON 扫描覆盖边界并对比零角度计数。预设角度均成功，现有研究数字不受影响。

## V3 独立复核通过

最终复核提交 `6140b4f0a9786efeeb64f2500e346594c2e57c34`，审查任务 `/root/reproduce`。

```bash
cd /workspace/review60/V3-P03
d=/tmp/review-60-reproduce-P03/v3
python3 -B gauge.py sweep examples/study.json "$d/study"
diff -qr evidence/study "$d/study"
python3 -B "$d/../probe.py" "$d/study"
python3 -B gauge.py measure ellipse --width 32 --height 8 --angle=-1e-16 --explain > "$d/tiny.txt"
python3 -B gauge.py measure ellipse --width 32 --height 8 --angle 0 --explain > "$d/zero.txt"
cmp "$d/tiny.txt" "$d/zero.txt"
OPENBLAS_NUM_THREADS=1 python3 -B "$d/extra.py" "$PWD" "$d"
```

P03-R1 已关闭。负微小角度单次 CLI 成功，含新误差分解的输出与零角度逐字节相同。两种角度在二维相位的四种组合同一扫描输出 24 行，各自的 12 条对应记录除输入角度外逐项一致。完整原始实验逐字节相同，独立像素判据、7,680 项计数及 462 个反例全部重现。

对新连续投影极限另行用轮廓投影测宽。矩形使用四个顶点，圆与椭圆使用 100,000 个均匀参数角的边界点；将旋转后的点投影到四个法线方向，用最大值减最小值。三种图形各取六个角度，包括负微小角、13.4°、179.9°、360.75°。合计 54 个连续估计与闭式差值最大 1.50×10⁻⁸，与有限边界采样的精度相容。该诊断限于文档中的三个凸形和方形格。
