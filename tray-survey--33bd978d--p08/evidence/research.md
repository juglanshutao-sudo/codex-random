# 需求、设计依据与来源

## 现场情境

2024 年 4 月 8 日的 PrusaSlicer #12563 讨论附有 MK4 项目文件。提交者报告尺寸为 220 × 220 × 70 mm 的零件在 2.7.4 遇到区域外提示；回复者尝试改变放置方向并提出微小旋转的可能。这是用户公开报告和回复者的推测，尚不能据此判定起因。2026-12-01 阅读了问题正文和回复。用户已知名义尺寸却难以直接找到越界点，这一事实支持为当前几何给出具体坐标的工作流。[原始报告及讨论](https://github.com/prusa3d/PrusaSlicer/issues/12563)

本项目设定的使用者是一位需核对共用零件的打印操作员。其流程是从装配软件导出 3MF、按设备可用坐标运行审计、根据实例路径回到原工程，在切片器复核最终摆放。用公开六圆柱文件在 60 mm 与 62 mm 两组边界上可观察到具体差异。未复现上述第三方问题文件，也未开展实体打印或用户访谈。

## 三个工程参照

| 实际查阅或运行的材料 | 目标与落实 | 尚有差距 |
| --- | --- | --- |
| 3MF Consortium Core 规范 §3.3、§3.4、§4.2，阅读矩阵序列、构建引用和不能拆开组件的定义 | 按行向量合成，对叶网格保存真实顶点编号，平移建议保持组件关系 | 只覆盖单部件核心三角形几何，无完整 XSD、拓扑或打印工艺检查 |
| lib3mf 的 CComponent、CBuildItem API 文档，查看组件与构建项各自的变换接口 | 区分资源、组件引用和构建项；同一网格可以输出多个可追踪实例 | 本实现无需加载 SDK，未运行 lib3mf，也未主张其扩展覆盖或 SDK 兼容性 |
| 3MF Consortium Samples 的 multiple_cylinders.3mf，实际解包、检查 XML 并运行审计 | 同一网格 46 个顶点，6 次放置。核对第 3/6 实例的顶点编号与边界差异 | 此官方文件只覆盖平移。另用带解析解的自制楔块测剪切、旋转和厘米换算 |
| PrusaSlicer #12563 的问题、工作流和回复 | 给出贴边容差、实际世界坐标、名义平移区间，便于操作者重新放置 | 本工具读入原几何，对切片器摆放策略及最终刀路不做预测 |

[3MF Core](https://github.com/3MFConsortium/spec_core/blob/master/3MF%20Core%20Specification.md) · [lib3mf CComponent](https://lib3mf.readthedocs.io/en/master/source/Cpp/lib3mf_Component.html) · [lib3mf CBuildItem](https://lib3mf.readthedocs.io/en/master/source/Cpp/lib3mf_BuildItem.html) · [3MF Samples](https://github.com/3MFConsortium/3mf-samples/tree/665e20dc4d7777fd4c9702bca86a2d4028440337/examples/core)

## 资源和授权

唯一复用的外部资产为未经修改的官方 multiple_cylinders.3mf，来自提交 665e20dc4d7777fd4c9702bca86a2d4028440337，SHA-256 为 4725faf69742bb8ed3be117284b6cb47a75e02cfa0f2da3675e6bccfa3f9d54f。版权为 © 2018, 3MF Consortium，BSD 2-Clause。全部许可和免责声明随样本分发。其余演示几何、程序与证据由本项目创建。[样本原件](https://github.com/3MFConsortium/3mf-samples/blob/665e20dc4d7777fd4c9702bca86a2d4028440337/examples/core/multiple_cylinders.3mf) · [许可全文](../samples/LICENSE.3mf-samples.txt)
