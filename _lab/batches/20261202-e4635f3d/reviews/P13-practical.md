# P13 雾中插景 · 独立实务评审

评审者为 `/root/bench`，冻结提交 `137e4cb9649344ee1f22071e40b4a9a67d0b7687`。按 git 树核对副本 25 个文件的 blob 值，在 Linux、Python 3.12.14、NumPy 2.3.5、Pillow 13.0.0 上用项目 CLI 操作。以下取 `r=/tmp/e463-bench`。用途为沿现有深度轴移动牌面，判断雾与栅栏怎样遮挡该牌。

## 合成、逐像素回读与恢复

```sh
p=examples/station
python -B depth_seams.py trace examples/one-ray.deep.json 0 0
python -B depth_seams.py compose "$p/plate.deep.json.gz" "$p/mist.deep.json.gz" "$p/plume.deep.json.gz" "$p/sign.deep.json.gz" --holdout "$p/fence.deep.json.gz" --at 64 47 -o "$r/middle"
python -B depth_seams.py compose "$r/middle/merged.deep.json.gz" --move exit 7 --at 64 47 -o "$r/back"
python -B depth_seams.py compose "$p/plate.deep.json.gz" "$p/mist.deep.json.gz" "$p/plume.deep.json.gz" "$p/sign.deep.json.gz" --holdout "$p/fence.deep.json.gz" --move exit 7 --at 64 47 -o "$r/direct"
```

解析样例中，单位前雾透射率 0.5，红牌与蓝雾合成线性 (0.5,0,0.5,1)。站台场景 224×128，导出的中层深图含 90,075 个样本。像素 (64,47) 的中层 PNG 为 (224,167,119,255)，移动后为 (193,155,130,255)。分别读取两种移动路径的线性浮点文件，最大绝对差 2.22e-16。重开路径保有 90,075 个深样本，直接合成为 86,404 个；已有分段的数量变化本身不影响这里的颜色。将有雾的例子作为 holdout 输入，得到具像素坐标的拒绝。拼错源 ID 后更正，同一目标目录可成功重试。

## 半成品丢失遮挡条件，重开移动会穿帮

README 的快捷流程用裁完 holdout 的 merged 重开后直接移动，且交接表写可再插入、移动。已有说明确实指出遮罩本身不会写入输出，但没有说明移动一个原本可见的样本也须重新考虑原遮罩。单像素构造可量出实际差异。card 为 z=1 的不透明红面，fence 为 z=2 的不透明遮罩面。两份输入的光线均按项目约定封装。

```sh
python -B depth_seams.py compose "$r/card.json" --holdout "$r/fence.json" --at 0 0 -o "$r/front"
python -B depth_seams.py compose "$r/front/merged.deep.json.gz" --move card 2 --at 0 0 -o "$r/slid"
python -B depth_seams.py compose "$r/card.json" --holdout "$r/fence.json" --move card 2 --at 0 0 -o "$r/slid-direct"
```

front 的轨迹标记 holdout_depth=2。重开时裁切深度变为 null，移动至 z=3 后仍为不透明红 (1,0,0,1)。从源执行相同移动，结果全透明 (0,0,0,0)。给重开命令再次传入原 fence 可修正这个前移到后方的方向。对于第一次合成已被裁掉的面，重新附上遮罩也无法找回它。

验收条件为将需要保留场景遮挡的双向移动清楚导向原始输入，或交付能按原始图层重算的配方。在已经裁过的产物上操作时应能辨认其状态和适用范围。分别用栅栏前移到后方以及从后方还原到前方的光线测试，检查线性 RGBA、PNG 和轨迹。

## 参照能力与适用范围

- OpenEXR 给出将一个体样本切开后应保持原色与总不透明度、重叠体的混合以及数值稳定性要求。项目的 alpha=.75 解析光线满足该约束，格式限于其 JSON/gzip 与单 alpha。[OpenEXR 深像素解释](https://openexr.com/en/latest/InterpretingDeepPixels.html)
- OpenImageIO 提供 deep_merge、deep_holdout、flatten 等独立操作。此工具交付的分段深图与线性结果可回读，保留后续调深所需的原始操作输入仍需清楚指引。[ImageBufAlgo](https://openimageio.readthedocs.io/en/stable/imagebufalgo.html)
- Nuke DeepMerge 提供从主输入裁去遮挡样本的模式，亦可选择按前景样本计算体遮挡。项目限定全不透明面作遮罩；这里的反例只用符合该限制的两个面。[Nuke DeepMerge](https://learn.foundry.com/nuke/content/reference_guide/deep_nodes/deepmerge.html)

初审结论为数值样例与站台场景可复现，重开操作的遮挡语义和交接说明需修复。
