# EXIF Frames / P06

2026-12-01 检查公开资料。Label Studio ML backend [#535](https://github.com/HumanSignal/label-studio-ml-backend/issues/535) 报告 UI 根据 EXIF 显示图像，而 Pillow 后端示例按原像素裁切，结果已有标注框裁错物体。CVAT [#738](https://github.com/cvat-ai/cvat/issues/738) 也记录了横竖照片重建任务后重新导入标注的过程。两者说明实际工作流会混用坐标框架。推断是照片档案员和标注工程师会受益于不改原图、可反向检查的批量迁移。未做访谈，未测节省人时。

| 参照 / 实际查看 | 关注点与可核查目标 | 边界 |
| --- | --- | --- |
| [Pillow ImageOps](https://pillow.readthedocs.io/en/stable/_modules/PIL/ImageOps.html)，官方源码 | 用其 EXIF 像素转置独立核对所有实测落点；对非正方形和镜像有用 | 它转换栅格；本工具交付标注 |
| [Detectron2 数据集约定](https://detectron2.readthedocs.io/en/latest/tutorials/datasets.html)，[检测数据源码](https://detectron2.readthedocs.io/en/latest/_modules/detectron2/data/detection_utils.html) | 显式区分连续像素边界和 COCO 整数关键点；对不符合源框架的画布尺寸报错 | 不提供训练、推理或任意增强 |
| [CVAT 导入问题](https://github.com/cvat-ai/cvat/issues/738)，实际项目 issue | 以重开导出文件、核对原图上的框和再变换还原作为验收流程 | 不提供多人标注界面，未运行 CVAT |
