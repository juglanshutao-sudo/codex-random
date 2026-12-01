# Ink Archipelago · 墨版群岛

把虚构岛链压成一张可以再次拉印的数码版画。创作者可以选择地貌、换种、升降潮位，调整刻点数与松弛次数，再拿到可缩放的 SVG、参数清单和 PNG 看样。三幅原作从群岛轮廓读到背坡，放大后能看见逐粒转向的小刻刀。

![第一版《狭水道》](editions/narrows-741-4300m-16p-t0.42.png)

| 构图 | 拉印 | 印面 |
| --- | --- | --- |
| I · The Narrows，氧化红与云杉绿 | [SVG](editions/narrows-741-4300m-16p-t0.42.svg) · [PNG](editions/narrows-741-4300m-16p-t0.42.png) | 弧形主脊与外海小岛夹出一片浅湾 |
| II · The Broken Caldera，靛蓝与赭色 | [SVG](editions/caldera-1932-5200m-16p-t0.42.svg) · [PNG](editions/caldera-1932-5200m-16p-t0.42.png) | 有缺口的环地抱住中心水域 |
| III · The Outer Skerries，玄武岩与铜色 | [SVG](editions/skerries-28-3600m-16p-t0.49.svg) · [PNG](editions/skerries-28-3600m-16p-t0.49.png) | 斜列岩脊在较高的水位下彼此分开 |

## 拉一张新样

本目录中执行。已实测 Linux、Python 3.12.14，基础库版本见 [requirements.txt](requirements.txt)。生成 SVG 仅需这三个库。加上 `--png` 会调用 PATH 上的 Inkscape（实测 1.4），把同一 SVG 渲染为 1200 × 1075 像素。SVG 纸幅为 240 × 215 毫米，标签用阅读器本地的通用衬线与等宽字族，跨机器字形会有差别。

```sh
python -m pip install -r requirements.txt
python edition.py --plate narrows --seed 741 --out pulls --png
python edition.py --plate caldera --seed 1932 --sites 5200 --out pulls --png
python edition.py --plate skerries --seed 28 --sites 3600 --tide .49 --out pulls --png
python edition.py --plate skerries --seed 28 --sites 3600 --tide .49 --out pulls --png --dpi 300
```

| 参数 | 可选范围 | 手感 |
| --- | --- | --- |
| `--plate` | narrows、caldera、skerries | 选择岛脊骨架和墨色 |
| `--seed` | 0…4294967295 | 改变山体变形、初始点与刻痕 |
| `--tide` | 0.28…0.62，默认 0.42 | 越高覆没的陆地越多 |
| `--sites` | 128…8500，默认 4300 | 调整划痕数，较少的刻点下刀更宽 |
| `--passes` | 0…80，默认 16 | 从随机选点逐次移向质心，0 保留原始采样 |
| `--format-version` | 1、2、3，默认 3 | 重现旧版的出刀、泳线与题签；旧版文件加版本后缀 |
| `--dpi` | 配合 `--png`，72…600 | 按纸幅输出带 DPI 的数字打样，文件名附分辨率；300 dpi 时为 2835 × 2539 像素 |
| `--out` | 目录 | 一组同名 SVG、JSON 与可选 PNG；重跑相同参数会替换同名文件 |

从 V2 起，题签明印潮位、松弛次数、种子、点数、版本和 12 位配方摘要。分离出来的截图或纸张也能判别。摘要取自按键名排序的 JSON 配方的 SHA-256 前 12 位。

同名 JSON 保存每轮能量、空单元数、拉印参数和 SVG 的 SHA-256。SVG 内也带生成配方，可离线查看并交付。若要改变印样，只改一个参数再对照两张图。

## 下刀与验样

三组原创椭圆脊在连续扭曲的多尺度噪声场中抬升，再按水位分出水陆。在步长为 2 的固定格网上，正密度来自陆地、背坡与窄滩。每个非零样本把质量交给最近的刻点。每轮把刻点移到辖区样本的加权质心，空单元从剩余加权误差最大的样本补回。每个质心获得一枚或两枚弯曲的透镜形切口，由局部梯度定向。海上的潮线取决于海岸距离，外海的水纹沿连续弯曲的波带断开。V3 使水纹在边缘逐渐收刀。过于接近相邻刻点的切口会在内缩沃罗诺伊边界剪裁并柔化边角，其余保留原始二次曲线。

能量为样本的质量加权平均最近中心平方距离，单位是印面坐标平方。它衡量采样误差，视觉判读另看成图。这里没有输入真实岸线，未做实体印刷和墨色校准。

```sh
python check_core.py
python -m pip install pillow==13.0.0
python check_editions.py
python check_labels.py --proof /tmp/archipelago-labels.png
python check_print.py --proof /tmp/archipelago-cuts.png
```

第一个命令核对手算质心、重复初始点、最近距离、能量轨迹以及同种重跑。第二项检验重建三份 SVG、解析内部配方并解码随附 PNG。标签验算还原三张 V1，并用逐字节哈希比对旧版。物理尺度脚本调用 Inkscape 重出初版与新版，用 300 dpi 单墨版实际像素检查细刀相接。

![外礁同一区域的 300 dpi 初版与第三版](evidence/print-comparison.png)

《外礁》上参与共同连通块的深色主刀中心由 1,504 减为 0。两次均测量相同的 2,375 个中心，各有 5 个落在抗锯齿覆盖率不足一半的像素中。相同阈值下深色面积减少约 39%，背坡变浅，丘脊的短刀更容易分辨。此数值只来自该版指定墨层的数字打样。

[题签相邻参数对照](evidence/label-comparison.png) · [V0 数值](evidence/v0-core.json) · [V1 归档](evidence/v1-editions.json) · [V3 复刻](evidence/v3-editions.json) · [300 dpi 实测](evidence/v3-print.json)。[构图比较与预定试验](evidence/plan.md) · [参考对照](evidence/references.md) · [阶段记录](evidence/rounds.md)。

## 来源与权利

本目录中的地貌骨架、生成代码、配色、刻痕与成图均为本项目原创。没有复制参考作品的图像或代码，SVG 不加载远程资源。NumPy、SciPy、ContourPy、Inkscape 与验证用 Pillow 由使用者自行安装，遵循各自的许可证。本目录未另行附加作品授权条款。
