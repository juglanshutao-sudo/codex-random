# 交接场景与参照

2026-12-01 UTC 查阅。画师通过 ORA 在不同编辑器间交接可编辑画稿。一次容易被忽略的问题是图层结构、透明度或混合规则在另一套软件中呈现不同，而嵌入的整图预览依然看起来正确。对相同文件重建并与预览比较，是本项目选择的检查方式。

- **直接需求证据。** Besprited 的功能请求 #299 明确要求与 Krita、GIMP 等交换分层文件，并以偏移、组、混合模式和几个真实编辑器写出的样本作验收。该记录来自软件项目，支持存在互操作任务。它没有提供独立验版工具的市场规模或使用者访谈。[原始功能请求](https://github.com/veritaware/Besprited/issues/299)
- **实际工作流。** Krita 的官方手册将 ORA 描述为由 PNG 图层构成的交换格式。由此推断，画师希望在交接前保留可编辑结构并核对导出后的视觉效果。可观察改善为一次命令给出像素差数量、位置与图层路径，免去逐层开关后肉眼判断位置的步骤。[Krita 格式手册](https://docs.krita.org/en/general_concepts/file_formats/file_ora.html)

| 实际查看的参照 | 能力与采纳点 | V1 对照与差距 |
| --- | --- | --- |
| OpenRaster 0.0.6 图层规范，读嵌套、透明度和合成章节 | 对照两种组隔离语义、顶层顺序及带符号图层偏移。 | 用同一重叠样本区分隔离组和直通组，支持三种操作。规范涵盖的其他混合及图元超出当前实现。[规范](https://www.openraster.org/baseline/layer-stack-spec.html) |
| GIMP 的 ORA 插件，读映射表、层属性和保存图层透明度的源码，另在本机实际重开示范 ORA | 对照 PNG 的透明度与 XML 层透明度分工，防止把同一透明度应用两次。 | GIMP 3.0.4 的示范导出与重建图逐像素一致；GIMP 自身支持更丰富的模式和编辑能力。[GIMP 插件源码](https://raw.githubusercontent.com/GNOME/gimp/master/plug-ins/python/file-openraster.py) |
| PhotoCraft 项目说明，读其 ORA 兼容表、限制及 Krita 语料交叉核验部分 | 作者报告部分混合规则存在可测差异，采用真实编辑器的合成图作独立判据。 | 本项目开放精确阈值、差异坐标和探针，但实际编辑器取样限于 GIMP 的原创图档，未复跑其 Krita 语料。[PhotoCraft 验证记录](https://github.com/storytold/photocraft/blob/main/docs/ora.md) |

关键难点是组透明度应用位置，以及重建算法与第三方编辑器对颜色、透明像素和取整的不同处理。合成差异能否归因到唯一图层取决于底稿和档案历史。工具只报告像素证据与覆盖它的图层。登记、编程与复核采用本批共享分工；使用了 Superpowers 调研、计划、测试驱动与完成前验证流程，开发依赖本地 Python、Pillow、NumPy 和 GIMP，不依赖外部图像服务。
