# P05 独立终验

审查者 `/root/p07`，未开发 P05。核验提交 `9c2b5e8183d4eca9217671306d8a4608665cdf20`，项目 Git 树 `7a85f3c5ae9e2c49c63bb320bbce5cb3f0c5a63f`，运行前项目相对该提交无 diff。主程序 SHA-256 为 `71d2180e7a758002847cfcdff9f347f4e0d053bcc1f05d5b64232a832ed02c37`。环境 Python 3.12.14、NiBabel 5.5.0、NumPy 2.3.5。此节针对该提交，所有自造输入写入独立临时目录。

## 原反例复验

用与 V1 报告相同的 NiBabel 头和同一组 float32 字段构造两份输入，实跑 `python3 -B crosscheck.py CASE.nii --json --voxel 0 128 0`。单独调用 NiBabel 的 `get_qform()` 和 `apply_affine` 核对真值。

| 原输入与 SHA-256 | 实测结果 |
|---|---|
| 正侧 3.5780000662e−7，`3488b00f3e5041b615d8d8605195ba04b1c1865b17c2a6d7d73e385fbc93ad49` | qform active；指定点为 (0.0883244661511, −127.999877929702, 0.153129912338474) mm。与 NiBabel 的三维距离为 3.8278e−13 mm。 |
| 负侧 −3.5780001278e−7，`832365de1beb6d1520742be6f062858d67bae89566cc3a6c280d737320ecdb04` | qform invalid、另一侧可用。NiBabel 拒绝解算并返回 w2 should be positive。 |

`python3 -B -m unittest discover -s tests -v` 的 9 项通过。可选参照环境执行 `python3 -B scripts/check_oracle.py`，5 个文件均与 NiBabel 一致，公开原始 example4d 的最大角点分量差为 2.84217e−14 mm。用初审脚本逐个调用 CLI 复核 6 个公开 NIfTI-1、不可接受的 NIfTI-2、qfac=0、退化仿射、NaN、未知空间代码和单位，结果与初审记录一致。

## V3 分解

独立把 NiBabel 解析的两矩阵直接相减。对每个选点输出四列分别与 `(S−Q)[:3,3]` 以及三个乘以其索引的差列比较，再独立穷举八角点。运行 `python3 -B crosscheck.py samples/shear-and-shift.nii --json --voxel 3 2 1`，返回指定点合计 (0,1,2) mm，模长 2.23606797749979；最大见证 (0,2,0)，向量 (0,2,2)，模长 2.8284271247461903。大端微米样本的位移 (3000,4000,0) µm、距离 5 mm。

另用 NiBabel 写一份带旋转、左手轴、跨空间代码、非均匀剪切和平移的 5×3×4 新文件 `extra-shear.nii`，SHA-256 `504e0dfb86ff34efe2f393a144ba304930eebf36fee88cc9e4c161ddd2e4d1c4`。用同一 CLI 核对最大见证 (0,0,3)，差向量 (−6.5,15.75,22) mm、距离 27.82647120998277 mm。选点 (3,2,1) 的四项拆解也和独立差列相符。代码不同的空间仍保留语义提示。

## 极端但可表示的共享原点

新增反例的 x 原点为 2⁵⁴ mm，超过常规影像范围，但在 NIfTI-1 float32 中可精确存储，且工具把两侧均判为 active。两套矩阵平移相同，q 的 x 尺度为 1 mm，s 的 x 尺度为 2 mm。实际差向量为 (i,0,0) mm。对 2×2×2 的体素格，最大差必为 1 mm。

下列脚本复现文件，SHA-256 为 `bd6d2f51e27a037ff25bdac3940149648a3cafc439861574894184f25030f884`。在临时目录执行：

```python
import numpy as np
import nibabel as nib
from pathlib import Path

q = np.eye(4)
q[0, 3] = 2.0**54
s = q.copy()
s[0, 0] = 2
h = nib.Nifti1Header()
h.set_data_dtype('uint8')
h.set_data_shape((2, 2, 2))
h.set_xyzt_units('mm')
h.set_qform(q, code=1)
h.set_sform(s, code=4)
Path('large-origin.nii').write_bytes(h.binaryblock + bytes(12))
```

运行 `python3 -B crosscheck.py large-origin.nii --voxel 1 0 0 --json`。选点的分解正确给出 (1,0,0) mm，但 distance_mm=0，maximum.ijk=[0,0,0]，maximum.distance_mm=0。两侧绝对坐标先相加再相减，1 mm 差异在双精度舍入时消失。建议让每一角点的距离来自有符号仿射差向量的范数，再依此选最大角点。最先遇到的正确见证是 (1,0,0)。

**本提交结论**：原近半转问题关闭，V3 在正常坐标及独立剪切案例中通过；共享超大原点时最大差与分解不一致，留待修正后复验。未进行临床定位、像素完整性、AFNI 或新一轮 FSL 实机核验。
