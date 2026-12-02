# The Root Exchange · 根的交换

三联版画记录一个三次多项式的两根如何沿半圆交换身份。墨青 A 与赭红 B 各走半周，金色 C 留在原位。首末两幅的未标号多项式完全相同。观察第 I 版左侧墨青扇面如何在第 III 版换作赭红，再看中幅用另一种几何连接两端。

![三联版画](edition/triptych.png)

[进入阅览室](edition/index.html) · [打开合印](edition/triptych.png) · [逐版采样记录](edition/counts.json)

## 重新套印

本地浏览器打开 edition/index.html 可浏览三联画、原尺寸单版、遮罩和计数。命令行需要 Python 3.12、NumPy、Pillow 和系统可用的 DejaVu Sans、Serif、Sans Mono、Serif Condensed Italic 字体；本次使用 Python 3.12.14、NumPy 2.3.5、Pillow 13.0.0。Debian 的 fonts-dejavu-core 与 fonts-dejavu-extra 提供字体。安装 Python 库与出图方式如下。

```sh
python -m pip install -r requirements.txt
python print_edition.py --spec edition.json --size 512 --out /tmp/root-exchange
python print_edition.py --size 128 --probe -0.8 0.6 --out /tmp/second-exposure
./verify.sh
```

从项目目录执行示例。编辑 edition.json 中的三对复坐标和相应的十六进制墨色，另选输出目录，即可给同一运动路径排另一套图。half_window 指正方形取景范围的一半，steps 设置 1 至 200 次更新，tolerance 设置到根的捕获半径。全段轨迹需保持分离并位于图框内。底图边长可取 32 至 1536；合印构图固定。演示版每幅 262144 个起点，三版未判定数依次为 196、9、196。输出里的三张原始遮罩逐像素对应单版；白点为计算预算内未判定，黑色为已判定。画面使用深色标出未判定点。

## 沿一条轨道读图

在阅览室展开 **Follow one starting point**，可观察同一个起点进入三个根盆的折线路径。正式版选择 −0.55+0.85i；三幅分别经过 6、5、6 次更新，依序命中 A、B、B，净角行程为 −4.551、+1.241、−4.551 弧度。首末路径重合，因同一个几何根换了身份而落在不同色墨上。中段接近另一几何位置，旋向也改变。[原始逐步坐标](edition/orbits.json)

`--probe RE IM` 可选择另一个取景框内的测试起点，无需改变整幅采样的计数。这条附加轨道使用与出图相同的更新器，并保留首、末点。选择过远跳步的轨道时，图框会裁切线段；原始 JSON 保留所有未裁切坐标。图中空心圆是起点，实心点标出三个根。
 
## 如何着墨

多项式 pₜ(z)=∏(z−rⱼ(t))。给定初始 A、B，令 m=(A+B)/2，d=(A−B)/2，则 A(t)=m+d exp(iπt)、B(t)=m−d exp(iπt)。C(t)=C。三版的 t 取 0、½、1。实部向右，虚部向上，在等距像素中心开始 Newton 更新。利用 p′/p=Σ1/(z−rⱼ) 求步长。命中容差圆即着该根的墨色；近极点的灾难性相消、非有限值或超出步数的像素列入未判定。占比按整幅采样方格计，不代表整个复平面或无限迭代的真实概率。

对最终命中根 r 的每条有效弦，累加 arg((zₖ₊₁−r)·conj(zₖ−r))。逆时针呈浅墨，顺时针呈深墨。到达捕获圆的最后一段与途经中心而无法区别方向的反向共线弦跳过。累计值通过 tanh 映射为墨色深浅。这是有限折线的净角行程，可能大于一整圈。分类统计将绝对值不超过 10⁻¹⁰ 弧度计为中性。

## 参照与出处

- 阅读 SciPy 的 Newton 接口和停止判据。其文档特别说明步长容差不能单独保证求到零点，本作已知三个根，直接检查到根的距离。工具的多种求根算法与适用范围更广。[SciPy Newton](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.newton.html)
- 实际查阅并在渲染中运行 NumPy angle，依据主辐角的正向及零值约定，另外处理穿过中心和最后一步。它只提供单次角度，本作按到达的根累积每段角差。[NumPy angle](https://numpy.org/doc/stable/reference/generated/numpy.angle.html)
- 阅读 Matplotlib 的 Mandelbrot 图例及其实现。该例把迭代量与明暗映射分开，使用光源和幂归一化表现浮雕；本作把通明程度留给有符号角行程，保留三个根的不同色相。未运行该示例或复制其素材。[Matplotlib 渲染图例](https://matplotlib.org/stable/gallery/showcase/mandelbrot.html)

本项目属生成艺术，目标是让观者看见“根的身份改变，端点几何仍然相同”。立项、四种候选视觉方向、阶段试印与验收记录见 [STAGES.md](STAGES.md)。设计使用 Codex Designer 自主创作版的方法；计算与制版使用原创 Python、NumPy 和 Pillow，阅览室实测使用 Playwright 与 Linux Chromium。未使用外部图像、字体文件或商业素材。自编代码及生成图版采用 MIT 协议，DejaVu 字体由本机提供。负责人 /root/p14，目录 newton-portraits--8e47ad13--p14。
