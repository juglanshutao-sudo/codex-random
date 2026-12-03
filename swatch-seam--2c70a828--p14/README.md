# 拼缝取样台 · Swatch Seam

从一幅小样长出一整版纹理。设计者可以保留笔触，观察接缝，把任一像素定位回原稿，再换种子、块宽或重叠做下一版。操作入口是 CLI，所有成品与工作样张都是可独立打开的 PNG。

[原创斜纹样张](demo/tideline/proof.png) · [原创斑点样张](demo/lichen/proof.png) · [成图定位回源块的实例](evidence/pixel-witness.png)

## 做一版、看接缝、改一版

Python 3.10+，NumPy 与 Pillow。实测 Python 3.12、NumPy 2.3.5、Pillow 13.0。若尚未安装所需包，请运行 `python -m pip install -r requirements.txt`。在本目录执行，输出目录须为新路径。

```sh
python -B swatch.py make samples/tideline.png prints/first --title Tideline --block 48 --overlap 14 --seed 731
python -B swatch.py trace prints/first 132 90 --png prints/first-detail.png
python -B swatch.py vary prints/first prints/second --seed 32 --block 36 --overlap 12 --width 420 --height 240
python -B swatch.py replay prints/first prints/reopened
```

1. 用自己的不透明 PNG、JPEG 或 PPM 替换样片。坐标按解码后的图像排列，原点在左上角，顺序 x、y。输入统一解码为 8 位 RGB，透明材料要先合成到自选底色。小样每边最多 8192 像素、面积最多 16,777,216 像素。
2. 打开新版的 `proof.png` 看整版、小样、接缝及同位置两种裁切的细节。取差异总和最大的规则网格细节示意。成品取无标记的 `texture.png`。打开 `seams.png` 看最终可见块的分界。
3. 用 `trace` 查某个点。橙框分别标出块在成图及源样片上的矩形，圆圈标记查询像素。首版 (132,90) 来自第 21 块、源图 (80,110)，两边 RGB 均为 (42,66,70)。块编号从 0 开始。
4. 用 `vary` 继承旧版设置，再改动选项。较大块保留更长的笔触，增加重叠给路径更多绕行空间。默认随机检查 72 个不重复位置，从误差不超过本池最优值 1.12 倍的集合均匀抽取。`--candidates`（1–512）与 `--tolerance`（0–2）控制计算量与选择自由度。图幅每边 1–2048，块宽 2–256 且须放得进素材，重叠 1 至半个块宽。最多放置 4096 块。
5. 搬移版次目录后可重开导出。最小归档只需同目录的 `source.png` 与 `edition.json`。重放按清单坐标重新铺块和求缝，并核对四个 SHA-256（归一化源图、成图、直缝图和来源映射）。重放独立于原素材文件名及随机搜索。校验失败时重新取齐同一版的两个文件，换新的目标目录重试。

## 怎样比较两条缝

旧画布仅在已覆盖区域参与候选评分，L 角只计算一次。每个选中块分别从底边、右边做三邻域动态规划，在对角线上找两支合计能量最低的汇点，回溯相接并分配新旧像素。边缘在完整虚拟块网格上运算，最后裁至指定尺寸。

`straight.png` 使用相同选块和顺序，每一带固定走中线。清单记两类结果。第一类在每步同一动态旧画布与新候选上比较两条路径的 RGB 平方误差和及采样长度，包含最后裁掉的网格边缘。第二类在两张裁切后的成图上分别看每条横、纵跨块邻边，累计两端 RGB 绝对差，除以三倍边数。原图自己的强边缘也会影响该平均跃变。

|样片|逐个核对的像素|动态边数 / 平均跃变|直缝边数 / 平均跃变|
|---|---:|---:|---:|
|斜纹 Tideline|71,680|6,374 / 28.41|3,712 / 38.01|
|斑点 Lichen|71,680|6,088 / 12.48|3,712 / 29.93|

两张图各选了 63 块。稀疏纹样和有方向的长线可能形成重复簇或局部断笔。边缘没有周期连续性保证。

## 文件与复验

- `quilting.py` 实现选块、拐点、拼接、映射和度量。`plates.py` 绘制样张，`swatch.py` 提供 CLI。
- `provenance.npz` 三个高×宽整数阵列为 `block_id`、`source_x`、`source_y`。清单第 i 行记录块 i 的输出左上角和采样左上角。输出像素严格来自输入的对应位置。
- `python -B probe.py` 对 100 个 L 形角穷举。`python -B verify.py` 通过公开命令核对两张版、搬移重放、种子、改版、裁边、错误恢复及整版来源。原始结果在 [V0](evidence/v0.json) 与 [V1](evidence/v1.json)。
- [立项、参照与验收](DESIGN.md) · [迭代记录](STAGES.md) · [数据和依赖许可](LICENSES.md)。本项目负责人为 P14。
