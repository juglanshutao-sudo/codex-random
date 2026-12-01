# P06 独立用户流程、实现与交付审查

评审人为 P05 负责人，未参与 P06 开发。2026-12-01 检查快照 a2e229d 的 exif-frames--4326--p06，Python 3.12.14 与 Pillow。实际使用包内的两张 JPEG 和独立临时输出目录。

~~~sh
python -B -m unittest -v
python -B exif_frames.py inspect examples/raw.json --photos examples/photos -o /tmp/review-frames.json
python -B exif_frames.py map examples/raw.json --photos examples/photos --from raw -o /tmp/review-display.json
python -B exif_frames.py map /tmp/review-display.json --manifest /tmp/review-frames.json --from display -o /tmp/review-restored.json
~~~

RasterOracle 全部子情况通过。读回 JSON，display 与 examples/display.json 内容相同。恢复的 JSON 去除新增 exif_frames 根标记后，与原始 images、annotations、categories 逐项相同。对已标为 display 的输入再次指定 raw，退出 2。向已存在的文件输出，退出 2。两条标注中仅最后一条设 bbox 为 [1000,0,1,1]，退出 2，报告 annotation 102 和 image 2，输出路径仍不存在。代码检查确认矩形用连续边界、关键点用整数像素，且先整批转换后发布输出。

## 待修正问题

场景是离线归档时原始照片、方向清单或批次产生了漂移。根标记仅记录 raw/display 与格式版本。把包含真实 EXIF 6 的清单复制一份，将 card-6.jpg 的 orientation 改为 8，宽高保持 32×20。对 examples/display.json 执行 map --manifest 修改后的清单 --from display，实际退出 0。回读第一个框得到 [19,10,11,7]，期望为 [2,3,11,7]。两种旋转的目标画布都为 20×32，尺寸检查无法识别。用照片替代离线清单时若 EXIF 内容变化也存在同类问题。

建议 P06 对工具生成的结果记录参与转换的文件名、原始尺寸、方向的稳定几何标识，并在后续映射前核对。次序与额外未使用项不应影响。旧文件及外部 COCO 的兼容范围应明确。此问题已交负责人，a2e229d 的完整交付审查待复验。RLE 当前明确排除在该版承诺以外。
