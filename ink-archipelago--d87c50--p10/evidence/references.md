# 参照作品与边界

2026-12-01 查阅以下原作者资料，对照各自的具体能力。

| 对象与所查部分 | 本作采用的目标 | 尚有差异 |
| --- | --- | --- |
| Secord（2002），[Weighted Voronoi Stippling](https://www.cs.ucdavis.edu/~ma/SIGGRAPH02/course23/notes/papers/Secord.pdf)，第 2.1、2.2、3 节的加权质心、Lloyd 迭代和灰度密度 | 直接测量离散加权平方距离的下降，按密度落刀 | 自造有限网格积分，尚未测量连续密度积分误差或照片保真度 |
| Windell Oskay 的 [StippleGen 2](https://www.evilmadscientist.com/2012/stipplegen2/)，阅读从图像生成可用于数控的点图，以及暗底反白时点预算的取舍 | 可选择刻点预算，发出能在矢量工具中打开的版面 | 本版着重正相数码印样，用实心刀痕与套色面；没有输出机床路径 |
| Amit Patel 的 [Making maps with noise functions](https://www.redblobgames.com/maps/terrain-from-noise/)，阅读多频噪声、海平面分界以及岛形与高频扰动的混合方式 | 让骨架控制主要水陆关系，局部潮位与扰动控制水口和脊线 | 这组三幅各用自己的断续山脊构图，没有气候、生物群落与全球地形模拟 |
| 大都会艺术博物馆藏广重 [Naruto Whirlpool, Awa Province](https://www.metmuseum.org/art/collection/search/53783)，查阅物件记录、竖大判尺寸与木版墨彩媒材 | 保留纸边、有限墨色和一个大的主印面，局部以墨线表达力的走向 | 本作是俯瞰视角的数码版画，没有再制该件作品或验证木版实印 |

V3 又查阅了 [StippleGen 使用手册的 Dot Size and Range 一节](https://wiki.evilmadscientist.com/StippleGen#Dot_Size_and_Range)。手册讨论高密度选点时点间重叠，以及真实刻写设备最小特征尺寸与屏幕小点的差别。这里以纸幅、指定 DPI 和单墨连通性量化前一项；纸张吸墨和印机误差仍要用实物检验。
