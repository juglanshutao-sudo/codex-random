# 参照与选择

2026-12-03 通过公开网页阅读器打开原始页面。下表记录查阅的位置及将其转化成的检验，未进行这些软件的性能对跑。

|来源及版本|实际查看|本项目的可测差距|
|---|---|---|
|[Viktor Chlumský / msdfgen](https://github.com/Chlumsky/msdfgen)，master README，访问日快照|Console commands 把单通道 sdf、msdf、mtsdf 分列，展示 range、pxrange、尺寸、平移及边缘锐度。|写出归一化坐标和有符号距离解码，测量尖端经单通道还原后退缩多少。|
|[Loop & Blinn，GPU Gems 3，第 25 章](https://developer.nvidia.com/gpugems/gpugems3/part-iv-image-effects/chapter-25-rendering-vector-art-gpu)，§25.2，2007|图 25-1、25-2 解释 TrueType 直线与定向二次样条，以及用隐式函数作覆盖判别。|用独立细分填充、8×8 超采样生成参考覆盖；对比多个输出尺寸。|
|[Abbas 等，SIGGRAPH 2016 Talks](https://history.siggraph.org/wp-content/uploads/2022/09/2016-Talks-Abbas_Practical-Analytic-2D-Signed-Distance-Field-Generation.pdf)，两页论文，图 1 及 Overview|文中从矢量直接求到段的距离，以对照先栅格化的距离变换，采用规范二次空间。|由任意控制点直接构造平方距离导数，单独核查驻点、重根、退化和端点，再与有误差上界的折线算法对跑。|

输入样本、实验证据及可视化均为本项目原创。以上仅作方法参照，无外部字体轮廓或论文图像嵌入输出。
