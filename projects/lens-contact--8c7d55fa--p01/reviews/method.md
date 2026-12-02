# 擦边透光 · 方法评审通过

项目 20261201-8c7d55fa-P01，作者版本 V3-author。评审任务 `/root/research_method`，角色为方法与实现评审。UTC 2026-12-02。审查提交 `651835e631111b36228ecdf9d647b9a7a0a34d45`。以 `git ls-tree -r` 取得该提交的路径和 Git blob ID，逐文件用 SHA-1 核对对象头及内容后复制到临时目录运行。系统为 Linux x86_64、glibc 2.41、CPython 3.12.14。 复算使用 mpmath 1.3.0。

## 实现及指标

逐项检查 `lens.py` 和 `study.py`。三个双精度方法共用几何分支、输入和二次幂尺度。直接公式保留负面积使相消可见；atan2 和 series 共用角度及弦高，仅在后者的小角弓形处切换展开。用 Fraction 形成指定间隙，对中心距做一次双精度转换，然后分别用理想距离与实际距离构造独立积分参照。读取 252 行时以尺度、比例、k 检查唯一性，并从十六进制距离解码反查最近舍入。只将尺度 0、k≥24 且实际正面积的 41 个形状纳入主比较。

另在 `python -B -` 中设 `mp.mp.dps=120`，将精确有理距离与半径分别转为高精度。归一大半径后，取 `a=acos((d*d+1-r*r)/(2*d))`、`b=acos((d*d+r*r-1)/(2*d*r))`，独立按 `a+r*r*b-d*sin(a)` 求面积，外切及分离返回零。252 行的理想和实际面积与表中 32 位打印值的最大相对差为 3.83×10⁻³² 以下。以各行双精度结果除以该参照，三个方法的主样本相对误差中位数分别为 3455.907、3.2434766×10⁻⁵、1.7763859×10⁻¹⁶；series 最坏为 7.0921746×10⁻¹⁶。10 个尺度无关形状因距离舍入而折叠。acos 的 18 个非正输出与原始表一致。

## 再现及边界

在临时项目根运行下列命令。单测 9 项通过，主扫描 252 行，补充扫描 39 行，三个 `diff` 均返回 0。

```sh
python -B -m unittest -q
python -B study.py run --out audit-repro
python -B study.py sensitivity --out audit-repro
diff -q results/sweep.csv audit-repro/sweep.csv
diff -q results/sensitivity.csv audit-repro/sensitivity.csv
diff -q results/summary.json audit-repro/summary.json
```

r=1/2 时，将接触点下方间隙从 1/2 个格距改为 3/4、5/4 个格距，实际间隙依次为 0、2⁻⁵²、2⁻⁵²，面积输入偏差为 −100%、+53.9601%、−28.4458%。另选注册表外的 r=3/8、5/8，在切点及其上方相邻数得到零；在切点下方相邻数，series 相对于上述 120 位算法的误差分别为 1.35×10⁻¹⁶、7.38×10⁻¹⁷。取相邻数的命令为 `math.nextafter(1+float(r),0)` 和 `math.nextafter(1+float(r),math.inf)`。数据来自确定性合成圆盘。当前结论适用于已测外切邻域，极端半径比、次正规面积和内切极限需另行实验。[计算实现](../lens.py) · [原始结果](../results/sweep.csv)
