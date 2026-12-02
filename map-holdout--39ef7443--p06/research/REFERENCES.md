# 需求与已有工具

**观察。** UBC 图书馆的 GIS 教程让操作者配准历史地图，检查误差向量，回到控制点调整位置或补点，再检查对齐结果。这是有出处的实际教学工作流。没有进行用户访谈，也没有用户规模统计。[UBC Library · Georeferencing](https://ubc-library-rc.github.io/gis-tools-workflows/content/12-georeferencing.html)

**推断。** 图书馆数字地图工作人员在发布配准标注前，可能愿意先查看“其余点对这一处原图标记的预测偏离多少”，再决定开哪一块原图。西贡样例中普通残差仅 1.879 米的点产生了 72.534 米留出偏差，提供了具体的复测场景。留出值依赖其他标记，不能据此确定是谁标错。

| 参照 | 本项目借鉴 | 此处的侧重点与差距 |
|---|---|---|
| [UBC 教程](https://ubc-library-rc.github.io/gis-tools-workflows/content/12-georeferencing.html) | 以实际回查原图位置作为操作终点 | 给出需复查的像素及地理误差；用户仍在地图编辑器中辨识地物 |
| [QGIS Georeferencer](https://docs.qgis.org/3.44/en/docs/user_manual/managing_data_source/georeferencer.html) | 普通拟合残差、均方根与目标单位 | 此处固定米制，另算逐点留出预测；QGIS 可交互编辑并输出配准栅格，本工具仅输出质检材料 |
| [Allmaps Georeference Annotations](https://docs.allmaps.org/georeference-annotations) | 读取右向、下向图像坐标及 GeoJSON 经度、纬度；分开每张附图的标注 | 保留源图及原始遮罩，一次拟合一个注释；不展开远程 JSON-LD、不栅格变形 |
| [Allmaps Analyze](https://github.com/allmaps/allmaps/blob/084eae5a0052d2423c245287a3c041fdddedf0f5/packages/analyze/README.md) | 已有几何质检，包括基于 RANSAC 的异常候选、整体 RMSE 和控制点退化警告 | 此处按确定性的逐点重拟合列出每个删除实验及训练凸包，记录无法检验的点；源工具还有网格畸变、遮罩等更广的分析能力 |

## 原始数据与版本

两个文件逐字节取自 Allmaps 仓库提交 `084eae5a0052d2423c245287a3c041fdddedf0f5`。2026-12-02 核对。各例目录附原模块 MIT 许可。这里只分发配准标注和计算输出，无栅格图像。

- **Boston, 1838**。Boston Public Library 藏品，Digital Commonwealth 编目推定制作年代为 [1840]，标识符 `commonwealth:9s161b02m`，页图 `9s161b03w`。标注页面文件名和页内 annotation ID 不同。文件 SHA-256 为 `1c3a309b647f14265982817a1bb07f4dea96f48375c59330e5202705e0d17937`。[馆藏目录](https://www.digitalcommonwealth.org/search/commonwealth:9s161b02m) · [原始标注](https://github.com/allmaps/allmaps/blob/084eae5a0052d2423c245287a3c041fdddedf0f5/apps/cli/test/input/annotations/813b0579711371e2.json)
- **西贡城区样例**。Allmaps 文档示例的图像源是 BnF Gallica 的 `btv1b530297676/f1`，6 个控制点。SHA-256 为 `1eec16190252af9205887f497a46bd8554a3300f513ce77658ed273b9d6c665a`。[原图](https://gallica.bnf.fr/ark:/12148/btv1b530297676/f1.item) · [原始标注](https://github.com/allmaps/allmaps/blob/084eae5a0052d2423c245287a3c041fdddedf0f5/apps/docs/src/data/georeference-annotation-example.json)
