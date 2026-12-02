# 独立审查：骨架细化、位图边界和证据重放

审查人是批次独立审查员 `/root/method`，未参与项目设计或实现。V1 提交为 `1f687d780981fb8bcc80d6e56646ce4d72c462fc`，初审时 `evidence/v1.sha256` 四项均通过，原实现 SHA-256 前 16 位为 `d51b27d42b3f7444`。在 Linux、Python 3.12.14 上调用真实 CLI，并使用 Pillow 读取 PBM、SciPy 标记连通域、scikit-image 0.25.2 计算参考骨架。

## 算法及拓扑

21×11 样例经 6 个子阶段从 93 个黑像素缩至 38 个。前景采用八邻接，背景采用四邻接。用 SciPy 对前景做 3×3 全邻接标记，对补上一圈白色的背景做十字形标记，再从背景分量数扣除外部区域。独立复算输入和结果，均有 2 个前景连通分量、2 个孔。端点从 2 个变为 3 个。枚举全部 512 个 3×3 黑白图，独立核算组件数与孔数均符合运行记录。

**方向差异。** 直接对原样例调用 `skimage.morphology.thin`，两结果相差 48 个像素。在全部 512 个 3×3 输入中，直接逐像素比较仅 409 组相同。先将输入旋转 180° 再调用参考实现，最后把输出旋回，样例和全部 512 个 3×3 输入均逐像素相等。两种实现先执行的方向条件不同；该约定会改变最终黑像素的位置。另将项目按北起顺时针的 8 个邻域位映射到旋转后参考库的权重 `[64,32,16,8,4,2,1,128]`。两个子阶段的查表判定各有 256/256 项一致。参考实现的版本与选择的比较方向均为复核条件。[scikit-image 0.25.2 源码](https://github.com/scikit-image/scikit-image/blob/v0.25.2/skimage/morphology/_skeletonize.py)

```python
import numpy as np
from PIL import Image
from skimage.morphology import thin

# 黑色像素作为前景，Pillow 将其解为零。
a = ~np.array(Image.open("examples/typeproof.pbm"), dtype=bool)
b = ~np.array(Image.open("evidence/result/skeleton.pbm"), dtype=bool)
print(np.count_nonzero(thin(a) != b))                     # 48
print(np.count_nonzero(np.rot90(thin(np.rot90(a, 2)), 2) != b))  # 0
```

## 输入与初审发现

测试单行 8 像素原始 P4，在尺寸后的 LF 与栅格第一个字节分别为 `23`、`0a` 和 `20`（十六进制），回写的栅格原样保持。另测 CR 作为分隔、LF 作为像素，以及 CRLF 分隔后紧跟 `23`，结果分别为 `0a`、`23`。尺寸后直接连 `#comment\n` 的输入也正确保留首个像素字节。项目的严格 P4 单图长度使 CRLF 与“CR 分隔+LF 像素”可以按长度区分。

V1 样例的 `input_sha256` 为 `8e1a1269…`，但源 P1 文件的实际散列为 `e968c0ea…`。前者对规范 P4 编码取散列，无法独自证明具体输入文件。向负责人提出区分源文件与像素表示。V2 通过真实 CLI 分别处理原 P1 与其规范 P4，两份源散列分别为上述两个值，两者的输入像素摘要均为 `8e1a1269…`，相同的输出摘要均为 `ecc19eca…`。schema 2 分别使用 `source_file_sha256`、`input_p4_sha256` 和 `output_p4_sha256`，该问题已关闭。

## 删点重放与修订复核

用 V3 的 `replay.py` 重放保留文件，全部 6 个阶段及实际磁盘上的骨架通过校验。另构造一份替换过程记录。将第一轮两个子阶段的删点 (x=1,y=1) 与 (x=6,y=1) 对换，再重新生成有序半开区间。SciPy 复核替换后的第一子阶段仍为 58 个像素、2 个分量、2 个孔、3 个端点；第二子阶段以后状态和最终骨架完全相同。保持报告中所有计数与最终文件，重放仍在第一轮第 0 子阶段返回退出码 2，诊断为 `witness mismatch at round 1 phase 0`。验证器重新求每阶段符合条件的全部像素并按位图核对。它与生成器共用本项目的删点函数，方向条件的独立验证由上面的外部参考提供。

```sh
python -B -m unittest -q
python -B replay.py examples/typeproof.pbm evidence/result --frame 1 0
```

修订复查时 14 项单元测试通过。`thinwitness.py` 的 SHA-256 为 `1ab8b6425c5c0522085d4ba80446808e29aae9e76692d56f0d4d02970eb9b893`，`replay.py` 为 `8061ca9274922e992682658c9032fe004fa5276eee039775ade6897872e3615d`，复核的 schema 2 证据为 `50163a01a3c15bf2e945fad8d652148bc124e0d377ab4fc9a21a16c169cc5524`。在所列输入和模型内，源文件辨识、真实算法对照、拓扑计数与重放检验均通过。该复核不推论更大图上的运行时间、端点数保持或唯一的几何中心线。
