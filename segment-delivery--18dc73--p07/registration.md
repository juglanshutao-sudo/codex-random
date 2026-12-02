# P07 立项依据

视觉标注负责人接收 COCO 全景标注时，需要把 JSON 中的每幅图、段号及类别与交付目录内的像素一一对应。2024 年 10 月 29 日，COCO PanopticAPI 的一名使用者报告了解压目录中的 PNG 数量与 JSON 不同并询问如何核对。这是一条用户报告，未确认其下载是否完整。官方评测代码会在预测掩模出现额外段号、段缺失、类别未知时抛出异常。我们据此选择将交件差异按图集中列出，并保留证据坐标。没有访谈或节省工时的实测。[公开工单 #63](https://github.com/cocodataset/panopticapi/issues/63) · [评测源代码](https://github.com/cocodataset/panopticapi/blob/7bb4655548f98f3fedc07bf37e9040a992b054b0/panopticapi/evaluation.py)

## 三个参照及差距

2026-12-01 查阅以下源码或操作指南。只运行了本项目及官方文件的独立读数探针。

| 参照 | 实际查看与借鉴 | 验证或范围 |
| --- | --- | --- |
| [COCO PanopticAPI](https://github.com/cocodataset/panopticapi/blob/7bb4655548f98f3fedc07bf37e9040a992b054b0/panopticapi/evaluation.py) | 查看 PQ 的逐图 ID 对账与 void 排除、非法类别检查。官方实现对预测数据重算面积。 | 读取项目自身两图样本，对账含 50 段的 JSON 并导出差异。此工具核查标注完整性，未实现 PQ。 |
| [Detectron2 0.6 数据加载器](https://detectron2.readthedocs.io/en/stable/_modules/detectron2/data/datasets/coco_panoptic.html) | 查看培训数据适配时对全景目录、逐图 segments_info 与原始类别 ID 的接合。 | 本工具保留数据集类别编号、掩模文件名和原始 image ID，定位导入前的问题。尚未做框架内训练测试。 |
| [MMDetection 2.24 提交流程](https://mmdetection.readthedocs.io/en/v2.24.1/tutorials/test_results_submission.html) | 查看数据布局、测试配置、类别表准备和提交步骤。交付者需维持 JSON 与掩模对应。 | 输出可由 shell 检查和交接的逐行 CSV。预测提交会省略几何字段，本版专用于带面积和框的训练/验证标注。 |

COCO 的逐图标注规定了 ID 与图像的连接键、黑色 void、实际段的类别和附加几何字段。交件核查器从原始三通道读数恢复 24 位 ID，不对类别色表做近邻匹配。区别于从轮廓生成覆盖率的 ROI 工具。[COCO 数据格式第 4 节](https://github.com/cocodataset/cocodataset.github.io/blob/master/dataset/format-data.htm)

## 有限先导与验收

最可能出错的是字节次序与逐图归属。V0 只读 COCO 上游两张 PNG 的调色直方图，用小端 RGB 解包，并检查去除 0 后的逐段计数。只要有一处 ID 或面积差异即失败。两个标注分别有 18、32 个非零段和 2712、7189 个 void 像素，完全吻合。该试验没有计算几何。完整入口还需在末端像素、同号跨图、双向缺段、类别不存在及无效路径上返回可复核的行。[V0 原始输出](evidence/v0.txt)
