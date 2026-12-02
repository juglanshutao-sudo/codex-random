# 需求与作品参照

实际读取日期为 2026-12-02 UTC。以下均为原机构或供应方的公开说明。样作与测试均由本项目另行制作。

| 参照 | 实际读到的能力或事实 | 与本次交付的比较和差距 |
|---|---|---|
| [National Gallery，《The Ambassadors》](https://www.nationalgallery.org.uk/paintings/hans-holbein-the-younger-the-ambassadors) | 馆方说明前景的长形在指定观看角度形成骷髅。 | 本作把正视点与偏移视点并列，观察者能够检查视点的作用。这里的变形跨越七个离散平面，图像中保留能看见的踏面；没有模拟人眼双目与连续移动。 |
| [MoMA PS1，William Kentridge《Stair Procession》](https://www.moma.org/calendar/exhibitions/4692) | 馆方将楼梯井的空间限制与这件白描装置采用的变形手法直接联系起来。 | 样作专门选择跨级仍易辨认的圆日、大色块与水道，在安装校样上检查。工具只处理直排立面，不能输出曲面或任意墙面的现场投影。 |
| [OpenCV，Basic concepts of the homography](https://docs.opencv.org/4.x/d9/dab/tutorial_homography.html) | 教程给出平面映射的齐次形式和用棋盘格演示的平面关系，并明确区分相机归一化坐标和已知内参。 | 我们使用实测眼点与平行立面的特例，尺度依深度改变，并用独立射线/实体检验覆盖可见域。没有从照片反求镜头参数，校样也不带透镜畸变。 |
| [Boldmedia Signage，Stair Riser Graphics](https://boldmediasignage.co.za/services/stair-riser-graphics/) | 供应方说明逐级测量、先看组合效果、按阶次制造和安装；踏面和梯鼻保留。 | 工程允许逐级高度、进深不同，提供安装视觉稿、按级实尺寸文件和拼页。宽度须统一，现场照片合成与材料选择仍由制作方处理。 |
| [Freeman / NRF 2025，South Concourse SG1](https://envision.freeman.com/show/nrf-2025/signs-graphics/staircase-graphics/stair-riser-graphics-sg1) | 已售出的具体展会制作位每侧有 28 级，列出每级 165.5 英寸宽、5.5 英寸高，并要求生产图与开印前校样。 | 具体工作单和供应方的现场流程共同支持逐级尺寸、编号及校样需求。我们推断这些文件也适用于小规模展陈试制，没有访谈、销售或用户测试数据。 |

早期候选 Wolfram MathWorld “Anamorphosis” 地址返回 404，未作为已读参照。外部页面仅用于研究与比较，图像、馆藏素材和代码均未移入项目。
