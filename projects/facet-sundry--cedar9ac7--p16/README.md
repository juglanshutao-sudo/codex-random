# 切潮 · Breakwater

一幅可以重新切面的原创玻璃版画。主浪从画面左下抬起，穿过橘日，向右折回。印版中的每个大台面、窄斜面和碎片都来自可编辑的凸多边形。

[![切潮，默认青绿配方](plates/preview.png)](plates/breakwater.png)

[3600 × 4500 印刷母版](plates/breakwater.png) · [A4 原寸局部样张 PDF](plates/press-proof.pdf) · [赭红配方样张](plates/ember.png)

## 印一版

在本目录使用 Python 3.10 或更新版、NumPy 和 Pillow 10.1 或更新版。Pillow 随附的 Aileron 子集用于版记。无字体、网络素材或 GPU 下载。

```bash
python -m pip install -r requirements.txt
python cut.py breakwater.png
python cut.py full.png --width 3600
python proof.py full.png proof-a4.pdf
python cut.py ember.png --width 640 --palette ember --light 152 --bevel 22 --profile single
```

母版为 300 ppi 的 RGB PNG，成品尺寸 12 × 15 英寸（30.48 × 38.10 厘米）。PNG 内的 Recipe 字段保存版本、配方和源几何的 SHA256。A4 PDF 把母版浪冠局部按 1:1 放置，另附全图缩览和该配方的真实截面。打印选“实际大小”或 100%，用直尺量页面底部的 50 mm 线。该校样已经栅格化复核，尚未经实体打印机和纸张打样。

| 制版参数 | 可选值 | 可见变化 |
|---|---|---|
| `--bevel` | 2–36 | 改变每条边向台面内收的宽度 |
| `--light` | 任意有限角度，360° 循环 | 环境亮带在不同朝向的斜面之间转移 |
| `--profile` | `terrace`（默认）、`classic`、`single` | 两道水平阶面、三段连续斜坡或一道长坡 |
| `--palette` | `lagoon`（默认）、`ember` | 调换玻璃、纸张和周围环境的色版 |
| `--width` | 320–5000 像素 | 成品宽度，原始长宽比固定为 4:5 |

## 改轮廓

复制 `breakwater.json`，修改某个 `vertices`，再使用 `python cut.py custom.png --scene copy.json`。可将整个列表替换为一块试片。坐标原点在画芯左上，x 向右，y 向下；画窗约 750 × 800 单位。相邻顶点依周界排序，支持顺时针或逆时针的严格凸多边形，各片按文件顺序叠放，画框外自动裁切。每片的 bevel 是全局切宽的局部倍率。玻璃色名为 deep、blue、teal、mist、pale、foam，二种调色板共享色名。

```json
{"format":1,"pieces":[{"vertices":[[80,340],[560,165],[620,482],[160,626]],"glass":"teal","bevel":1.2}]}
```

从每个像素量到凸轮廓各边的内侧距离，最短的一条给出朝向。高度折线的局部斜率决定法向，镜面反射方向在冷暖色带中采色。背景的太阳、网点和潮痕另经染色与斜面位移。截面按像素覆盖范围计算，小尺寸画芯另以两倍分辨率采样。该模型用于纸版图像，未模拟三维多次反射或真实玻璃的光谱。

## 版本与复现

| 阶段 | 实际输出及结果 |
|---|---|
| V0 | [最小截面实验](evidence/v0.py)检验同距异向、连续高度、台面及外侧符号。[六处取样](evidence/v0.txt) |
| V1 | 手排 60 块玻璃，完成双配色和大幅导出。[首次样张](evidence/v1.png) |
| V2 | 盲审指出日轮在浪冠下几乎消失，重置圆弧位置与浅色玻璃透射比例。功能审发现循环重排顶点会改变颜色，统一顶点顺序。四边形轮换由 50,129 个差异像素降至 0。[第二版](evidence/v2.png) · [独立报告](reviews/p15.md) |
| V3 | 将 GIA 阶梯形切面的平行层次用于浪冠，在斜面间切入两个小平台。增加单坡、三坡备选及实际尺寸印样。[同位置局部对照](evidence/v3-comparison.png) |

`python verify.py` 在临时目录实际导出并读取不同轮廓、光向、截面、切宽与色版，检查周期性、非法输入保全、内置配方与原样重现。[本次运行记录](evidence/v3-tests.json)

要按本次环境重印相同文件，可使用 Python 3.12.14、NumPy 2.3.5 和 Pillow 13.0.0（带 FreeType）。上面的 `full.png`、`proof-a4.pdf`、`ember.png` 即交付文件对应的配方。缩览图使用 `python cut.py preview.png --width 800`。本机重新渲染的母版和 PDF 均与交付文件逐字节一致。

## 参照与材料

- GIA 的 step cut 示意说明冠部切面的上、下边近乎平行。借用沿轮廓等距产生折线的构造，让水浪长边有连续高光。[Gem Cutting Styles，图 2-05、2-06](https://www.gia.edu/gia-news-research-value-factors-gem-cutting-styles-definitions)
- PBRT 三版比较汽车在相同几何和不同环境图下的表现，以方向关联入射环境的亮度。本作自定义一圈冷、暖反光带随光向旋转。[Infinite Area Lights，图 12.19–12.20](https://www.pbr-book.org/3ed-2018/Light_Sources/Infinite_Area_Lights)
- 普林斯顿大学艺术博物馆将 Albers《Pillars》中的平整色域联系到其喷砂玻璃画，并指出几何并置制造空间错觉。作品保留大块净色，太阳作为可识别的透射背景。[Pillars，1928 作、1970 印](https://artmuseum.princeton.edu/art/collections/objects/12525)

以上三项于 2026-12-02 查阅，只参考原理和材料组织。轮廓、配色、版面、数值公式和输出均为本项目原创，不含参照图像或源码。项目在 Python 3.12.14（PSF）、NumPy 2.3.5（BSD-3-Clause）及 Pillow 13.0.0（MIT-CMU）环境实测。Pillow 随附 Aileron Regular 子集的字体 name 表和 Sora Sagano 的发布页均注明“No Rights Reserved.”。[Aileron 作者发布页](https://dotcolon.net/fonts/aileron/)

设计选择参考 Codex Designer 的 Wish 原生分支，实际运行方式为本地 Python 生成。
