# 数据来源与署名

官方示例是 COCO Consortium 的 COCO 2018 Panoptic Dataset 标注，取自 COCO PanopticAPI 的固定版本。保留完整两幅标注 PNG 和完整原始 JSON，只修改了本地文件名或目录名。研究论文为 Kirillov 等，Panoptic Segmentation。未包含 Flickr 原始照片。[上游样本](https://github.com/cocodataset/panopticapi/tree/7bb4655548f98f3fedc07bf37e9040a992b054b0/sample_data) · [COCO 条款](https://cocodataset.org/dataset/termsofuse.htm) · [标注许可 CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [论文](https://arxiv.org/abs/1801.00868)

| 上游 sample_data 下的文件 | 本地 official 下的文件 | SHA-256 |
| --- | --- | --- |
| panoptic_examples.json | annotations.json | 0cb35c1ca579fdd8e4bd19ac9dc032bda3338d721590f6e84fb20bd147081455 |
| panoptic_examples/000000142238.png | masks/000000142238.png | 588dd9e84b35d32a2032d62610969b5391aaecb566d13476d343e9a4b593b2b1 |
| panoptic_examples/000000439180.png | masks/000000439180.png | 4d87bda0dfb7d5193149bce705ccc1fdbc75bfeeafbd519eb85bf975d1992548 |

上游软件的 BSD 许可附于 [upstream-license.txt](official/upstream-license.txt)。手绘的两个微型布局、正常 JSON 与故障 JSON 由 P07 负责人为本项目创作；两种 JSON 共用一套像素，可用 [make_hand.py](hand/make_hand.py) 重新生成。手绘标签的色表用于显示，故意与实例像素不同。
