# 阶段记录

## V0 · 层区间与色槽映射

先写 experiment.md 的四项证伪条件；用 FontBuilder 建立可安装的样本和原创轮廓，手写原始 COLR/CPAL 以便重叠区间真实出现在文件中。运行 python tools/make_sample.py、python tools/v0_probe.py，结果见 v0.txt。fontTools 读取结果与事先列出的槽序列、前景及半透明分量吻合。本实验只覆盖小型有效字体。

## V1 · 可操作审计

实现独立原始表读取、范围与版本检查、正反查询、前景及空闲槽、CPAL v1 标签、命令筛选和 JSON。运行 python -m unittest discover -s tests -v；六组测试通过，含多种损坏字段子例。v1-demo.txt、v1-impact.json 为实际命令输出。v1-freetype.txt 为 FreeType 实际枚举结果，soundings.ttx 为独立 TTX 表转储，specimen.png 是打开核对后的两配色字体渲染。局限包括物理颜色记录的联动需人工按编号反查，尚未提供版本差分。V1 交独立评审。
