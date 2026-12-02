# 切潮 · Breakwater

一幅可以重新切面的原创玻璃版画。主浪从画面左下抬起，穿过橘日，向右折回。印版中的每个大台面、窄斜面和碎片都来自可编辑的凸多边形。

![切潮版画](evidence/v1.png)

## 印一版

在本目录使用 Python 3.10 或更新版、NumPy 和 Pillow 10.1 或更新版。Pillow 随附的 Aileron 子集用于版记。无字体、网络素材或 GPU 下载。

```bash
python -m pip install -r requirements.txt
python cut.py breakwater.png
python cut.py full.png --width 3600
python cut.py ember.png --palette ember --light 152 --bevel 22
```

输出是 RGB PNG，写入 300 ppi 建议分辨率和完整参数；3600 × 4500 相当于 12 × 15 英寸。可调整的切宽为 2–36 个制版坐标单位，光向以度表示，360° 为一个周期。印版与浏览缩图使用同一个渲染器。图像是 RGB 数字样张，纸张、墨水和显示器各有色差。

## 改轮廓

复制 `breakwater.json`，修改某个 `vertices`，再使用 `python cut.py custom.png --scene copy.json`。可将整个列表替换为一块试片。坐标原点在画芯左上，x 向右，y 向下；画窗约 750 × 800 单位。相邻顶点依周界排序，支持顺时针或逆时针的严格凸多边形，各片按文件顺序叠放，画框外自动裁切。每片的 bevel 是全局切宽的局部倍率。玻璃色名为 deep、blue、teal、mist、pale、foam，二种调色板共享色名。

```json
{"format":1,"pieces":[{"vertices":[[80,340],[560,165],[620,482],[160,626]],"glass":"teal","bevel":1.2}]}
```

环境按镜面反射方向采色，截面沿最近边垂线向内爬升，三段高度斜率不同，最终接入平坦台面。背景的太阳、印点和潮痕在玻璃中加色、沿斜面位移。单位为画面单位，效果是印刷风格化的几何近似。

## 参照与材料

- GIA 的 step cut 示意说明冠部切面的上、下边近乎平行。借用沿轮廓等距产生折线的构造，让水浪长边有连续高光。[Gem Cutting Styles，图 2-05、2-06](https://www.gia.edu/gia-news-research-value-factors-gem-cutting-styles-definitions)
- PBRT 三版比较汽车在相同几何和不同环境图下的表现，以方向关联入射环境的亮度。本作自定义一圈冷、暖反光带随光向旋转。[Infinite Area Lights，图 12.19–12.20](https://www.pbr-book.org/3ed-2018/Light_Sources/Infinite_Area_Lights)
- 普林斯顿大学艺术博物馆将 Albers《Pillars》中的平整色域联系到其喷砂玻璃画，并指出几何并置制造空间错觉。作品保留大块净色，太阳作为可识别的透射背景。[Pillars，1928 作、1970 印](https://artmuseum.princeton.edu/art/collections/objects/12525)

以上三项于 2026-12-02 查阅，只参考原理和材料组织。轮廓、配色、版面、数值公式和输出均为本项目原创，不含参照图像或源码。项目在 Python 3.12.14（PSF）、NumPy 2.3.5（BSD-3-Clause）及 Pillow 13.0.0（MIT-CMU）环境实测。Pillow 随附 Aileron Regular 子集的字体 name 表和 Sora Sagano 的发布页均注明“No Rights Reserved.”。[Aileron 作者发布页](https://dotcolon.net/fonts/aileron/)

设计选择参考 Codex Designer 的 Wish 原生分支，实际运行方式为本地 Python 生成。
