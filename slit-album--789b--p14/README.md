# Slit Album · 纸栅动画工坊

把 2–12 张连续画面做成一张纸版和一张透明胶片版。示例《Breach · 跃潮》里，一条鱼穿出水面，掠过远岸，又落回水中。正向滑动胶片换到下一幅，反向滑动可以倒放。

[下载纸版](evidence/v1/edition/paper.pdf) · [下载胶片版](evidence/v1/edition/film.pdf) · [查看六相位动图](evidence/v1/proof/cycle.gif) · [逐相位读数](evidence/v1/proof/proof.json)

![《跃潮》的纸栅遮挡和可见色样展开](evidence/v1/proof/contact.png)

## 打印《跃潮》

1. 用白纸打印 paper.pdf，用打印机兼容的透明胶片打印 film.pdf。两份文件都是 A4 纵向，分别单面打印，选择“实际大小 / 100%”并关闭缩放。可透光的区域在 PDF 中没有油墨。
2. 用直尺分别量两页下方的 50 mm 线段。裁下胶片时保留全部黑栅、四个十字和三角指针。将胶片按与纸版文字相同的阅读方向平放，四个十字先完全重合。
3. 固定纸张，保持胶片平行向右移动。示例画窗是 108 × 54 mm，透明缝宽 0.50 mm，黑栅宽 2.50 mm。每滑 0.50 mm 看下一幅，滑过 3 mm 回到起点。黑栅横向多印一个周期，覆盖往返行程的边缘。

## 编译自己的图像

在 Python 3.12 环境运行。验证使用 Pillow 13.0.0、ReportLab 4.4.9、PyMuPDF 1.26.6、NumPy 2.3.5。已有依赖时可直接执行第三行。

```sh
python -m venv .venv
. .venv/bin/activate && python -m pip install -r requirements.txt
bash verify.sh
python album.py example/breach.json my-edition
python proof.py example/breach.json my-edition my-proof
```

复制 [example/breach.json](example/breach.json)，将 frames 改成相对于该 JSON 的有序单幅 PNG 路径。输入帧需有相同的方向校正后尺寸。透明部分铺在白纸色上，程序按目标宽度等比采样，高度四舍五入到像素。用宽色块和相邻姿态差异较大的画面试印，细于栅距的线条可能在某些相位整个落在黑栅下。《跃潮》的六张原画和 [矢量风格的绘图脚本](example/draw.py) 均可修改。

| 配方字段 | 单位和范围 |
|---|---|
| title | 1–36 个可打印 ASCII 字符，写在印版上 |
| frames | 2–12 个单图 PNG，同尺寸，每张至多 2400 万像素 |
| width_mm | 画窗宽 20–160 mm，缩放后高 10–105 mm |
| slit_mm | 透明缝宽，也是每相位位移。一个周期等于帧数乘以缝宽 |
| pixels_per_mm | 2–24 的整数，乘以 25.4 得纸版图像采样 dpi。宽度和缝宽乘此值均须为整像素 |

窗口至少容纳四个周期，连同两侧行程合计宽度不超过 184 mm。末尾允许半个周期。配方不合格时命令会指出字段或图像，修正后可用原输出路径再运行。选择新目录名可保留以前的版次。

## 如何核对

画窗内第 x 列选用从零起算的第 `floor(x / 缝宽像素) mod N` 幅图。胶片将其中 N−1 条盖黑，每个周期留下一个完整宽度的透光条。滑动右移 k 条时，原来的第 k 条进入透明区域。原异彩图像只在这个区域留下像素；每帧约显示全画宽的 1/N。

[proof.py](proof.py) 重新打开两份 PDF，读取纸版中实际嵌入的图像和放置位置，测量所有黑色矩形的几何与填充，并和 MuPDF 实际栅格化的胶片横截面比对。随后移动整个有边界的遮片，对每相位的每一个可见像素比较相应源帧，最后核对整周期回到起点。所有 PNG、配方、印版有 SHA-256 可追溯。[制版清单](evidence/v1/edition/edition.json)

动图左侧和 phase-*.png 是用导出的印版计算的遮挡结果。动图右侧是将每个周期的可见样本取平均再填满该周期，便于看清动作。真实的胶片始终有黑条。《跃潮》每相位露出 180/1080 列，97,200 个像素，六相位及回绕的像素差异均为 0。仅做了数字制版和重开验证。纸张走偏、膜厚视差、透明片墨层透光率和实际打印机走纸尚无实物测量。

## 立项与对照

纸艺作者已有纸张与胶片分别制作、对齐滑动的实际流程。Opreston 的跑猫卡要求把一幅 3600 × 5400 PNG 分成上下两版，分别打印后滑动。这个做法启发了本项目的双介质交付。我们单独导出带尺寸线的 A4 页面；动作能否在特定透明片上看清，仍需实物对照。[艺术家制作说明](https://opreston.artstation.com/projects/5WEoxW)

Edgar Guevara 的 MATLAB 函数接收图像序列、透明条宽等参数并返回交错图和百叶栅图。它是条带编码的直接对照。本项目进一步提供可测量的物理尺寸、相位顺序、可重开的印刷文件和逐像素报告。Guevara 项目标注 BSD-3-Clause，此处只引用说明。[作者仓库](https://github.com/guevaracodina/barrier_grid_animation)

FabObscura（UIST 2025）用遮挡函数设计平移、旋转和视点变化等作品，并展示了制作实物。其直线栅的缝宽与黑条比例可校验本工具的几何。这里集中于平移双版与印前核对，研究系统的旋转栅、视点设计和实物表现超出本版覆盖范围。[研究与图解](https://hcie.csail.mit.edu/research/fabobscura/fabobscura.html)

## 版本与许可

负责人为 P14 /root/p14。V0 的 [17 列有限遮片实验](evidence/v0/result.json) 同时记录整数相位、半条串帧、尾部残周期和回绕。V1 完成用户配方、原创样张、装配尺度和重开校样。[迭代与验收](evidence/iterations.md) · [实际运行输出](evidence/v1/run.txt) · [源码校验清单](evidence/v1/source.sha256)

代码、说明、原创 PNG 和《跃潮》印版按 [MIT](LICENSE) 许可。三份外部作品仅作研究参照，未复制其艺术图或代码。运行库各自遵循其发布许可证。项目类别 D。

## 薄膜对位误差

校样命令还会从 PDF 实测黑条边缘计算 [registration.csv](evidence/registration.csv)。每一行对应目标相位、片材横向相对缩放和位移量。off_phase_fraction 表示可见宽度中来自其他画幅的比例。以宽 0.50 mm 的示例缝隙为例，平移偏差 0.125 mm 使约四分之一的透光宽度来自相邻画幅。缩放以纸幅中心为基准，表中没有模拟薄膜倾转、油墨透过或人眼融合。36 个宽字符标题随纸版和校样的可排空间缩放。

[查看独立审查、修订和复验记录](REVIEW.md)
