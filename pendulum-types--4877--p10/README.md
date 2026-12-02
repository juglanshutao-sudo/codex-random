# 摆迹字帖 · Pendulum Types

[打开四张 A3 矢量图版](plates/pendulum-types.pdf)　·　[看三种手势同页叠印](evidence/proof-4.png)　·　[原始运动谱](score.json)

先看第一页的实心起点，沿青墨、赭墨、紫墨三个等长时段读到空心终点。曲线每次从左向右穿过纸面中央的细线，会在下方的时间谱留下一笔。最后翻到第四页，一行一个手势，灰色留住原相位，赭色给出起摆相位偏移后的同一段时间。三页独幅适合并排挂放，第四页适合摊在桌上近读。

## 重印

在本项目目录运行，Python 3.9+ 标准库，无联网步骤。

```sh
python3 -B edition.py --score score.json --phase 0 --out reprint
```

打开 `reprint/pendulum-types.pdf`。用 `--phase 30 --out reprint-plus30` 改变三个手势的 B 模起始相位并另存。版次指纹取自解析后的整份谱和相位，不包含机器时间。相同程序、谱与相位在本机逐字节重印。输出为四页 A3 PDF、四张可分开处理的 SVG 与穿越记录 CSV。输出目录中同名结果会重写。打印选 A3、原尺寸 100%，或在阅读器中放大。渲染图为数字打样，纸张、墨水和实际印刷质量尚未测量。

|图版|读什么|默认谱结果|
|---|---|---|
|I　Sway|从窄斜叶到宽弧扇开的过程|54 秒，29 次向右穿越|
|II　Braid|上下双回环之间的编结|48 秒，22 次向右穿越|
|III　Ravel|三瓣折回的线束与中心交叠|54 秒，22 次向右穿越|
|IV　Phase register|同一尺度、前 8 秒，固定三次试印|每行依次减 45°、原位、加 45°|

## 如何读谱

对两个正交模态分别计算 `u_i(t)=A_i exp(-dt) cos(2πf_i t+φ_i)`，角度输入用度，内部转换为弧度。以 `mode_angle_deg` 对两分量作平面旋转得到纸面 x、y。纸轴的运动方程为 `q″+2d q′+Kq=0`，其中 `K=R diag((2πf_i)²+d²) Rᵀ`。一般旋角下 K 有交叉项，0° 给出独立轴。f 是阻尼后的模态频率。旋转、归一化的幅度和共同的线性衰减是本作品的模型假设。它们没有经过某一件机械仪器的标定。

`nominal_cycles=[a,b]` 由作谱者指定。A 模经过 a 周的时间 `T=a/fA`，B 模相对 b 周的余角 `360(fB T−b)` 印在页底。Sway 每 1.852 秒多走 7.20°，相对相位转一圈约 92.59 秒。余角刻画相位漂移，阻尼仍使下一圈缩小。穿越采用相邻采样前负后非负的规则线性插值，起点落在门线上不重复计数。CSV 中 y 向上为正，单位是归一化的纸轴位移。图版以三段不同墨色指定先后，谱中的罗马序号同时给出顺序。各独幅自动适配版心，第四页内九格共享尺度。

**自编谱**　保留三项 movements、三段 passages。每项有双频率 0.05–2 Hz、双振幅 0.05–1.5、双初相 ±360°、共同衰减率 0–0.3/s、旋角 ±180°、整数时长 6–90 秒、整数名义周数 1–12。采样 24–240 Hz，最快周期至少 32 点。试印三角度须互异并含 0°。页名限 1–16 个 ASCII 字母、空格、连字符，edition 为 1–12 个字母、数字、连字符。短于 8 秒的谱会把所有试印统一缩短到最短谱时长。三张原谱通过的误差阈值不可直接外推给新谱。

## 实验与版本

- V0 先写入[判据](evidence/v0-protocol.md)，对三个手势做五档采样，参数先于排版固定。96 Hz 的最大中点偏差依次为 0.01842、0.02158、0.01512 mm，所有事件数与 192 Hz 一致。48 Hz 三谱都超出预设 0.05 mm。[原始表](evidence/v0.csv)
- V1 实现双格式制版、起讫点、门线时间谱、名义回归余角、固定相位叠版以及重印入口。数值差分独立代入运动方程，同时核对四页 PDF、SVG 结构、CSV、相位变体和异常输入。运行 `python3 -B check.py` 复核。运行 `python3 -B probe.py` 重做 V0 原始表。提交的默认数字样张来自实际生成 PDF。[验证记录](evidence/v1-verification.txt)
- 自看四页完整渲染，又核对 390 像素整页缩略图。主图与纸幅完整；手机整页的数值小字需要放大阅读。独立审查及实物打样尚无结果。[第一页](evidence/desktop.png) · [第二页](evidence/proof-2.png) · [第三页](evidence/proof-3.png) · [第四页](evidence/proof-4.png) · [小图](evidence/small.png)

## 版式取舍

依据设计分支 `8485e3bc873d5c6395afc0cfbcbae52560ca8ce3` 的 SKILL、design-methodology、craft-patterns 和 daylight-editorial 示例，分别比较了四种版面。横向手卷能从左到右表现时间，但拆散了同点复访的回环。三联标本墙利于辨认整体手势，单张中的每个环却太小。黑底仪表盘便于定位中轴和刻度，但大量底墨会主导打印。最终采用浅纸独幅与同尺度校样页：先读单条曲线，再以一张九格叠版比较起摆相位。时间放在画面下缘，空间中心留给轨迹。基准输出无需浏览器，键鼠、触屏与减动效依赖读者自己的静态 PDF/SVG 阅读器。

## 读过的参照与差距

1. Newton & Co. 1909 年双摆绘图器馆藏说明写明笔与画桌沿正交方向摆动、移动重物能调节摆速。这里借取纸面双坐标和调频观念，尚无硬件配重、摩擦标定或笔压模型。[Science Museum Group · Newton harmonograph](https://collection.sciencemuseumgroup.org.uk/objects/co60159/harmonograph-by-newton-1909-harmonograph)
2. Ivan Moscovich 的《Orbital》（1970）以彩色内外螺旋叠置。馆藏说明启发以重叠墨迹构成整体；本作把每种墨色明确对应到时间段，图形由自编谱生成。实物笔迹、透墨与套印偏差尚未模拟。[Science Museum Group · Orbital](https://collection.sciencemuseumgroup.org.uk/objects/co8726985/orbital-harmonograph-by-ivan-moscovich)
3. UC San Diego 经典力学讲义 26.1 从两个等质量耦合振子推导正则坐标及逆变换。这里采用正交模态与共同衰减，并测纸轴方程残差。讲义中更一般的质量矩阵、任意耦合和多自由度情形超出这张谱。[UCSD · Lecture 12-02](https://courses.physics.ucsd.edu/2009/Fall/physics110a/documents/Lecture12-02.pdf)

本项目的 Python、谱、文字与图版以 MIT 授权，第三方参照仅作阅读链接。所有笔迹由本地解析式生成，无复制的馆藏图像。PDF 使用标准 PDF 字体名，SVG 提供通用衬线、无衬线和等宽回退，具体替代字体取决于阅读器。[许可证](LICENSE)
