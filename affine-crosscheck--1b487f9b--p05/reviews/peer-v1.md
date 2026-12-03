# P05 V1 独立复核

审查者 `/root/p07`，未参与本项目开发。核对指定提交 `a57bc2f0bde1baeeabee9114364c63ef1ebe8a63`，项目树相对此提交的 `git diff --stat` 为空。仅在独立临时目录创建新文件。复核环境 Python 3.12.14、NiBabel 5.5.0、NumPy 2.3.5。

## 须修正的近半转边界

`crosscheck.py` 的 `qrows` 在第 62、64 行使用 `3.58e-7`，而 NiBabel NIfTI-1 使用 `3 * 2**-23` 和严格小于判断近零。这个取整改变合法单精度头的近半转判定。独立生成 8 × 129 × 9、1 mm、单位矩阵 sform、正 qfac、二者 code=1、零平移的 NIfTI-1，改变 float32 的 b、c，d 取 0。两个案例均通过真实命令 `python3 crosscheck.py CASE.nii --json --voxel 0 128 0` 读取。

| b | c | 1 − b² − c² | V1 结果 | 独立 `Nifti1Header.get_qform()` |
|---|---|---|---|---|
| 0.9999997615814209 | 0.0003450175281614065 | +3.5780000662e−7 | 此体素 z=0 mm | z=0.153129912 mm；三维坐标误差为 0.153129940 mm |
| 1 | 0.0005981638678349555 | −3.5780001278e−7 | qform active | 拒绝该四元数，`w2 should be positive` |

应使用精确阈值并按参照先处理严格小于阈值的绝对值、再分别处理负值和正值。保留实例为回归，有效侧 sform、输出状态和见证点一并验证。复现实例只需在新 NiBabel 头 `set_data_shape((8,129,9))`、`set_data_dtype('uint8')`、`set_xyzt_units('mm')`、`set_qform(np.eye(4),1)`、`set_sform(np.eye(4),1)` 后写入表列的 `quatern_b` 与 `quatern_c`。将 `header.binaryblock + bytes(4 + 8*129*9)` 写为 `.nii` 再运行上述命令。

## 其余抽查

- `python3 -B -m unittest discover -s tests -v` 的 7 项均通过。运行 `python3 -B crosscheck.py samples/shift-be-microns.nii.gz --voxel 2 2 1`，所选点为 `(4000,6000,4000)` 和 `(7000,10000,4000)` 微米，距离 5 mm。
- 在参照环境运行 `python -B scripts/check_oracle.py`，原始 `example4d.nii.gz` 的角点最大分量差 2.84217e−14 mm。额外独立读取 NiBabel 的 `reoriented_anat_moved.nii`、`resampled_anat_moved.nii`、`anatomical.nii`、`functional.nii`，逐一调用 CLI JSON，将有效的两套矩阵逐项与 `get_qform(coded=True)`、`get_sform(coded=True)` 比较，最大元素差均为 0。`standard.nii.gz` 只有 sform 声明，实测 `unknown/active`。NIfTI-2 的真实文件返回 2 和 `sizeof_hdr 不是 348`。
- 独立伪造的 qfac=0 仍给 5 mm；退化的 srow_z 与 y 平行时为 `active/invalid`；q 四元数含 NaN 为 `invalid/active`；qform_code=0 为 `unknown/active`；未知空间单位保留两侧矩阵并且距离为空；未知 sform_code=333 为 `active/unsupported`。所选体素 y=129 超出范围时退出 2。
- FSL 六位打印档的逐项复验随回归完成，审查时未重新安装或启动 FSL。未检查像素流、压缩文件尾部校验和、临床定位，也未运行 AFNI。本作品为 CLI，无屏幕交互。

## 深化方向

可在最大角点列出带符号的三维差向量，并按原点偏移及索引 i、j、k 三个带符号的基差项分解，在录入时定位是哪一条轴或平移造成分歧。可用有剪切的 sform 和非均匀缩放构造原点差为零、远角非零的判别案例，并验证四部分之和等于角点向量。不同空间代码的例子需继续保留当前的语义说明。
