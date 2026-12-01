# 黑地摇版 · The Ebb Shell

退潮后，一枚扇贝立在潮沟边。把六张校样依次排开，先能辨出壳的左缘，再看到右侧肋沟、铰合部的生长纹与泥滩上的水光。这个命令行版画工作室让版画课的观者比较同一块黑版在不同刮削程度下的印痕，也可以把某个区域留黑，另拉一套对照样。

![退潮扇贝的六个同版状态](edition/contact-sheet.png)

[六页 A4 版画册](edition/edition.pdf) · [第六状态原尺寸灰度成品](edition/state-06.png) · [版次记录与图像散列](edition/edition.json)

## 拉印

在项目目录中使用 Python 3.12 创建环境，安装依赖。每次指定一个新的输出目录。

```sh
python -m pip install -r requirements.txt
python atelier.py my-edition
python atelier.py quiet-flat --seed 192 --width 1200 --height 840 --steps 8 --exposure 1.15 --region shoal=0.25 --region shell=1.1
python -m unittest -v
```

| 参数 | 作用 |
|---|---|
| `--seed` | 0 至 4294967295。改变贝壳倾角、肋数、潮沟形态、摇版点位及纸纹。默认 619。 |
| `--width`, `--height` | 每边 192 至 2000 像素，总像素上限 240 万。默认 960 × 660。 |
| `--steps` | 从未刮的黑地到最终印痕等间隔取 2 至 12 个状态，默认 6。 |
| `--exposure` | 最终刮削强度，0 至 1.5。默认 1。设 0 可复印整套黑地。 |
| `--region` | 可重复输入 sky、shoal、shell 的局部强度，每区 0 至 2。默认均为 1。0 保留该区版齿，交界处仍有邻齿墨迹的扩散。 |

逐状态 PNG 都使用同一坐标、画幅与灰度尺度，可以叠放看差。PDF 每页印一张，使用 A4 横纸并按比例置中，末页为成品。联系表在缩略图右下标出该次刮削强度。`edition.json` 记录参数、每个状态的完全磨平齿数、平均灰度及 PNG 的 SHA-256。PNG 的 300 DPI 元数据用于原幅打印，PDF 将版面单独适配 A4，实际输出解析度随所选像素数改变。

## 从黑地到壳光

1. 在整数像素格上发三轮随机优先级，每次只接受排斥半径邻域内的胜者，已有点周围禁止落点。欧氏最近点把底板划到各版齿名下。黑地的少量深灰变化来自各齿含墨量及固定纸纹。
2. 曲线和极坐标场画出扇贝。径向肋、沿扇面推进的生长线与不同角度的受光形成壳光。铰合部单独绘制。海天线与潮沟使用另一组曲线。所有状态共享这些几何形状。
3. 每颗齿保留固定硬度。在局部目标亮度、分区强度和全局刮削量共同决定的深度下逐步磨平，部分版齿先脱落。邻域平均近似纸上墨迹扩散。增大刮削强度时，每个像素的灰度只会上升或持平。

这是一个离散几何近似。点位在像素网格上，多轮优先级筛选没有连续平面采样的各向同性保证。模型没有模拟真实铜板受力、滚刀痕迹、压印深浅或油墨黏度。图像为原创程序绘制，构图限于这一枚潮滩扇贝。

## 作者验证记录

默认版共 87,297 颗齿，六次完全磨平的数量依次为 0、46、300、1,006、2,276、4,375。画面平均灰度从 15.26 升至 56.96，量程为 0 至 255。重新运行默认命令并比较目录，六张原样 PNG、联系表、记录和 PDF 均逐字节一致。已查看联系表，并用 Poppler 转绘末页检查印面、页脚和边距。五项测试覆盖冲突距离、状态间逐像素单调性、分区、种子、重复导出和无效输入。记录来自 Python 3.12.14 和 requirements.txt 所列环境，项目现为作者自测 V1。

## 取材与出处

- 大都会艺术博物馆描述摇刀粗化整版，刮刀与磨光器逐区减低挂墨能力。程序保留“黑地先成，逐区减墨”的顺序，真实手工摇刀纹理与铜版变形留给实体制版。[Elizabeth E. Barker, The Printed Image in the West: Mezzotint](https://www.metmuseum.org/essays/the-printed-image-in-the-west-mezzotint)
- Escher in Het Paleis 把《眼睛》的一张印本标为第七、最终状态。此处用统一版号把一次刮削序列印成册，观者可以定位每一张校样。壳的构图、版刻及图像均独立生成。[Escher in Het Paleis, Mezzotint](https://www.escherinhetpaleis.nl/en/about-escher/techniques/mezzotint)
- Bridson 定义了最小点距，用候选环带和活动列表实现连续空间采样。本作采用可实测的欧氏排斥距离，使用有限像素格上的并行局部筛选；采样速度和频谱没有对照复现论文。[Robert Bridson, Fast Poisson Disk Sampling in Arbitrary Dimensions](https://www.cs.ubc.ca/~rbridson/docs/bridson-siggraph07-poissondisk.pdf)

作者编写全部绘图、渲染、排版和测试代码，未打包外部图像、示例代码、字体或训练素材。NumPy 与 SciPy 使用 BSD-3-Clause，Pillow 使用 MIT-CMU，ReportLab Toolkit 使用 BSD 许可证。联系表优先调用系统 DejaVu 字体，缺字库时采用 Pillow 默认字形，字体变化可改变联系表字节。PDF 选用标准 Times 与 Courier 字体。项目没有另授软件许可证。
