# EXIF Frames

把照片档案的 COCO 人工标注在**原始像素**与**按 EXIF 观看**的坐标之间双向迁移。输入一批原图或已导出的方向清单，输出可在对应解码方式下使用的 COCO JSON。原图始终只读。

例如，样例中的红框在 32 × 20 原图上为 `[2,3,11,7]`。EXIF 6 顺时针旋转后，画布成为 20 × 32，框为 `[10,2,7,11]`，位于原框左上像素的关键点从 `(2,3)` 移到 `(16,2)`。框的右边界在 17；右侧最后一个像素的索引是 16。

## 运行

需要 Python 3.11+ 和 Pillow。验证环境为 Python 3.12.14、Pillow 13.0.0。在本目录运行，下面输出文件名需尚未存在。

```sh
python -m pip install -r requirements.txt
python exif_frames.py inspect examples/raw.json --photos examples/photos -o frames.json
python exif_frames.py map examples/raw.json --photos examples/photos --from raw -o display.json
python exif_frames.py map display.json --manifest frames.json --from display -o restored.json
python -m unittest -v
```

`--from` 指既有标注所在坐标系；应根据标注前端采用的解码方式选择。对正方形和镜像照片，仅从宽高无法推断方向。`--photos` 读取每张 JPEG 的原始宽、高和 IFD0 Orientation，标签缺失按 1 处理。`--manifest` 可使用经确认的离线清单，格式见 [frames.json](examples/frames.json)。原路径保留在 COCO 的 file_name 中；目标消费者须以与输出坐标相同的方式解码原照片。程序仅尝试写指定的新文件，省略 `-o` 时输出到标准输出。

## 数据约定

| 字段 | 约定 |
| --- | --- |
| images | COCO 数字 ID，file_name 相对照片目录，width/height 必须与声明的源坐标系一致。 |
| bbox | 连续边界 COCO XYWH，宽高严格为正，可到达整幅图的右/下边界。支持小数，浮点运算可能出现末位舍入。 |
| keypoints | COCO 整数像素索引，0 ≤ x < W，0 ≤ y < H。保留原始语义索引与可见性；未标注关键点为 0,0,0。 |
| segmentation | 多段简单多边形，按连续边界变换，保留顶点顺序。镜像会改变有向绕序。支持非压缩 COCO RLE，列优先顺序与二值面积随取向转换；压缩字符串 counts 需先由上游解码。 |
| 其他字段 | 保留类别、面积、ID、名称及描述元数据。输入限 COCO 实例/关键点；自定义空间字段（如旋转框、相机内参）、全景和视频格式不在支持范围内。 |

输出在根层写入 `exif_frames.frame` 和几何摘要。回转时校验本数据集使用的文件名、原始宽高和方向；交换方向 6 与 8 即使尺寸相同也会被拒绝。清单行顺序与未参与图片不影响摘要。摘要只标识坐标映射，未校验照片内容。早期 version 1 标记没有摘要，只核对坐标系。重复指定相反的源声明将报错。对未标注坐标系的外来 COCO，使用者提供的初始 `--from` 为依据。未识别的坐标约定不能靠交换宽高补救。

## 机制与验证

对八种方向作换轴和坐标反射。边界使用 W−x 或 H−y，像素索引使用 W−1−x 或 H−1−y。矩形变换两个对角点并重建最小角；正交变换使转换后仍为轴对齐矩形。逆变换先取得新尺寸，交换方向 6 与 8，其余六种为自逆。照片只需读取 JPEG 元数据。框、关键点及多边形的处理时间与坐标数成正比。非压缩 RLE 遮罩逐张展开、转置并重新编码，处理时间和额外内存均随该张画布的像素数增长。数据集 JSON 整批载入内存。

两张样例是本项目生成的带真实 EXIF 标签的 JPEG 测试卡，并附上[原始标注](examples/raw.json)和[观看方向标注](examples/display.json)。需求、参照与差距见[调研记录](docs/research.md)。项目负责人为本批 P06（20261201-43268cd3），目录 exif-frames--4326--p06。

## 被镜像的实例遮罩

V3 可在与边界框、关键点相同的调用中处理非压缩 RLE。输入 size 为 [高,宽]，counts 从背景开始按列优先交替计数。每张遮罩必须正好覆盖源画布；单张上限 3200 万像素。转置后重编码可合并冗余零长游程，恢复的像素标签应完全一致。运行 `python3 -m unittest -v test_masks` 可对非正方形、全景/全背景和所有八种取向逐像素复验。

V0 用 Pillow 的实际栅格转置核对点和框。V1 实现双向迁移、两张有真实 EXIF 的样片和完整 CLI。V2 根据独立评审为新生成结果加入几何指纹，同尺寸的方向 6 与 8 被替换后，程序会在写出前报告清单不符。V3 扩大到逐像素实例标签，使用独立的坐标映射重建预期图像。[原评审及清单反例](../_lab/batches/20261201-43268cd3/reviews/P06-review.md)
