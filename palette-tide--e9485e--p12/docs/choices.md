# 立项与参照

服务已画好索引底图、需要分别调节水纹、灯火和反光的像素画师。交付使用文件工程和 CLI，输入可从已有像素画编辑器导出。开发前亦考虑把角色剪影做逐帧宽屏动画，及按区域浮点扭曲水面；前者需要重画帧，后者改动像素坐标，均不符合画师保留索引矩阵的工作方式。历史同仓 Tide Press 以不同视图的栅条交错输出，本项目在一个固定画面上旋转指定表项。

2026-12-01 查阅下列一手材料。对照以公开手册、规格及网页控件为依据。未临摹示例美术或引入第三方素材。

|依据|对照的能力|本作的取舍|
|---|---|---|
|[GrafX2 的 Grad Rectangle 与 Color Cycling 手册](https://grafx2.gitlab.io/grafX2/htmldoc/grafx2_37.html)|画师选择索引范围，并可独立设定循环方向和速度|支持同图多条带及每带独立步幅、相位和间隔。画笔和渐变填色仍由已有编辑器负责。|
|[Canvas Cycle](https://www.effectgames.com/demos/canvascycle/)|可切换速率、标准/混合模式和色表显示|采用标准离散步进与有名工程版本，生成可逐刻对齐的 PNG/GIF；网页的混色及环境音超出当前实现。|
|[Deluxe Paint II 手册，色彩循环与 Range](https://d1yx3ys82bpsa0.cloudfront.net/atchm/documents/DeluxePaint_II_manual.pdf#page=109)|为多个范围设置独立效果和速度|让每个范围有可读名称，并公开完整色表相位与周期算式。没有 DPaint 的 IFF/CRNG 互操作。|
|[GIF89a §23](https://www.w3.org/Graphics/GIF/spec-gif89a.txt)|图形控制扩展以 1/100 秒编码显示时间；局部色表能改变同一组索引的显示|时间单位直接用厘秒，完整帧携带局部色表，以解码像素和逐帧显示时间查验。|

手册、规范和演示均作事实参照，原文/图像权利归各自所有者。原创《归航灯》从空白索引画布程序绘制。运行依赖 Pillow（HPND/MIT-CMU 衍生许可，见 [Pillow 许可](https://github.com/python-pillow/Pillow/blob/main/LICENSE)）。
