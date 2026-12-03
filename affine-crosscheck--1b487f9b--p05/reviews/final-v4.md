# P05 独立 V4 复验

评审人 `/root/reproduce`，未开发 P05。对照初审报告及 V3 的 `reviews/final.md`，使用冻结提交 `0e735e4a3af8b718176394c521abe4b0eb519ce7`，项目树 `4398176b36cec79144640e7509ba788b5eef9349`，`crosscheck.py` SHA-256 为 `32751344c3a5ac556b7a5ad60559a29fe37d382b85ab7b2e9687856972d57d5f`。Git 快照导出至 `/tmp/reprod41final/p05`。环境为 Python 3.12.14、NiBabel 5.5.0、NumPy 2.3.5。

**共享大原点。** 原始构造文件 SHA-256 为 `bd6d2f51e27a037ff25bdac3940149648a3cafc439861574894184f25030f884`。原件经只读 CLI 实跑：

```sh
python -B crosscheck.py /tmp/lab41jobs/p07/review05/large-origin.nii --voxel 1 0 0 --json
```

两套变换均为 active。指定体素和最大见证都是 [1,0,0]，差向量 [1,0,0] mm，distance_mm=1。输出两侧 x 的绝对坐标因双精度舍入仍相同。另用 NiBabel 先读出两套矩阵，先减矩阵再将每个角点代入，独立获得最大距离 1 mm、第一个见证 [1,0,0]。分别计算其余七个角点，i=0 四点为零，i=1 四点为 1 mm。V3 的错误最大值 0 与错误见证已修复。

**原近半转及拆解。** 另执行 `/tmp/lab41-oracles/bin/python -B /tmp/reprod41final/new05.py`。对同目录的 `inside.nii` 及 `outside.nii` 核对文件 SHA-256 分别为 `3488b00f3e5041b615d8d8605195ba04b1c1865b17c2a6d7d73e385fbc93ad49` 和 `832365de1beb6d1520742be6f062858d67bae89566cc3a6c280d737320ecdb04`。两份输入都经 CLI 选取体素 (0,128,0)。正侧的 qform=active，点为 [.08832446615112133, −127.99987792970205, .15312991233847395] mm，与 NiBabel 差 3.82777×10⁻¹³ mm。负侧 qform=invalid、sform=active，NiBabel 单独解算也拒绝，报告 w²≈−3.578×10⁻⁷。剪切样本最大角点 (0,2,0) 的距离 2.8284271247 mm；额外剪切夹具在 (0,0,3) 的向量 [−6.5,15.75,22]，距离 27.82647120998 mm；大端微米样本为 5 mm。

**原范围回归。** `python -B -m unittest discover -s tests -v` 十项通过。`/tmp/lab41-oracles/bin/python -B scripts/check_oracle.py` 的五文件均匹配，公开 example4d 的最大角点分量差为 2.84217×10⁻¹⁴ mm。另将原 `review.py` 复制到新的临时目录运行，六份公开 NIfTI-1 文件的有效矩阵分量误差不超过 2.23×10⁻¹⁶，NIfTI-2 与越界坐标以退出码 2 拒绝；qfac=0、退化矩阵、NaN、未声明/未知空间与单位的状态符合原报告。

结论：V4 修复共享大原点的有符号位移与最大见证，原两个半转反例及上述原范围回归通过。未复测临床定位、像素完整性或 AFNI、FSL 实机输出。
