# Burr Field · 夜间铜版集

把一块摇黑的铜版逐次磨亮，再拉出同版的连续印样。三幅原创题材分别让光穿过盐雾、蛾翅和冬日干果膜。可以沿用题材，编辑工具压力和笔路，也可以用自己的灰度图从空版起稿。程序离线运行，输出可印刷 PNG。

![低潮灯塔，盐雾中的扇形光束、崖壁和波峰，同一版的第三次磨光](examples/low-water.png)

[灯塔的四张连续状态](examples/low-water-states.png) · [夜蛾样张](examples/moth.jpg) · [干果膜样张](examples/honesty.jpg)

## 拉印

从项目目录执行。发行环境使用 CPython 3.11+、NumPy 2.3.5、Pillow 13.0.0。

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python burr.py list
python burr.py pull moth --seed 47 --width 1200 --dpi 300 -o moth.png
python burr.py edition beacon --seed 47 --width 900 -o low-water
python burr.py pull low-water/score.json --seed 47 --width 900 --state 2 -o second-state.png
python -m unittest -v
```

`pull` 默认选最后状态。`--state 0` 是原始黑底。`edition` 生成每一状态的装框样张、并排比较的 `register.png`、包括外部蒙版的配方副本以及 `edition.json`。清单包含印版像素尺寸、种子、分辨率、依赖版本、每张版心的 RGB SHA-256 与平均亮度。重放时使用清单中的种子和宽度。输出路径须为新路径，已有的印样受到保护。

`--width` 取 240–1800 像素。高度为宽度的 72%，纸边另计。`--dpi` 只写像素密度元数据。例如 1200 像素、300 dpi 对应 4 英寸宽的版心。宽度变化会重新生成齿痕，印同一版时请保持种子、配方、宽度和依赖版本一致。纸上的画面按正向坐标设计。程序仅模拟齿高、局部磨光及油墨转移，未校准真实铜板、纸张与压印机。

## 两张试印之间，哪里被磨亮了？

选同一印次内任意两个递增状态，再给一个关注位置。命令会从已经落盘的装框 PNG 裁出版心并对照清单哈希。纸边、题签和页码不参与测量。

```sh
python burr.py compare low-water --from-state 2 --to-state 3 --at .713 .29 --threshold 12 -o lantern-change
```

![同一灯室局部的第二状态、第三状态及其灰度差，标尺为原图 16 像素](examples/low-water-detail.png)

`detail.png` 将选中位置的 64 × 64 像素以最近邻放大四倍。前两格保持同一坐标，第三格显示灰度增量。看灯室栏杆时，第二格中提亮的水平线在第三格上清晰可见，线外仍为黑色。可用 `--at 0.3 0.8` 把放大镜移到波峰。`lift.png` 则保留整幅原始灰度差，`threshold.png` 用白色标出达到阈值的区域。

`change.json` 中的 `qualified_pixels` 是新旧两张样片的 8 位灰度差达到阈值的像素数。此例有 28,446 个像素达到 12 级，占版面 4.88%。按文件的 300 dpi 标签折算，名义面积约 203.91 mm²；实际纸上的面积取决于打印缩放。阈值针对数字图像灰度，无纸张反射率标定。[完整测量](evidence/low-water-change.json)

## 编辑一块版

内建配方在 [scores](scores/) 中。每个状态含一组依次施用的工具。运行一个带外部灰度蒙版及手绘路径的完整例子：

```sh
python burr.py edition examples/transit.json --seed 128 --width 600 -o eclipse
python burr.py pull eclipse/score.json --seed 128 --width 600 -o contact.png
```

复制 [日蚀配方](examples/transit.json) 与[灰度蒙版](examples/transit-mask.png)到同一目录。把 `subject` 设为 `blank` 可以独立制版。外部蒙版按配方位置解析，缩放至版心；使用 8 位灰度或单色图。黑色保留齿，白色完全施压。下面展示一个状态的完整工具定义：

```json
{
  "name": "Beads at contact",
  "tools": [
    {
      "path": [[0.632, 0.392], [0.639, 0.410], [0.644, 0.427]],
      "radius": 0.0025,
      "feather": 0.0015,
      "pressure": 0.86
    }
  ]
}
```

| 参数 | 如何落在版面上 |
| --- | --- |
| `angles` | 每个角度是一遍摇刀，单位为度。改变方向或增加遍数会改变整块底版。 |
| `path` | 从左上角起算的归一化点列。横、纵坐标各在 0–1。圆头半径和羽化宽度按版宽换算。 |
| `image` | 灰度蒙版路径。独立印次会把蒙版复制进可搬移的 `masks/` 子目录。 |
| `field` | 该题材的参数化工具。可用名称见相应 [beacon](scores/beacon.json)、[moth](scores/moth.json)、[honesty](scores/honesty.json) 配方。 |
| `pressure` | 0–1，每次只移除当前齿高的一部分。相同位置重复施压会逐步逼近纸白。 |

### 印刷中文题签

中文配方可在顶层添加 `"font": "fonts/YourFont.otf"`，路径相对配方。拉印前会逐字检查题名与状态名的字形。需要分发字体授权文本时，添加 `"font_license": "fonts/LICENSE.txt"`。整套印次把字体和所列授权文本一起归档，移动后再印仍使用同一字体。

```sh
python burr.py edition examples/transit-zh.json --width 413 --seed 809 --dpi 180 -o chinese-proofs
```

[中文日蚀配方](examples/transit-zh.json)附有一个仅含示例用字及拉丁字符的 Noto Sans CJK SC 子集。改写其他中文标题时，指定覆盖所需字符的完整字体文件。子集采用 [SIL Open Font License 1.1](examples/fonts/OFL.txt)。

## 工艺与画面

每一道摇刀将坐标转到刀口方向，以较长的行程间隔、较短的横向齿距及轻微的相位偏摆累积椭圆齿痕。作者绘制的程序蒙版只改变持墨高度。每一道工具更新同一个数组，纸纹在整组状态间固定。比对原始 RGB 像素即可辨别一个局部是否真的被磨过。

- 大都会艺术博物馆的工艺文章描述了摇黑、刮削和磨光如何改变储墨能力。这里把齿高保存为连续值，让局部压力乘在已有齿高上。原作使用实体铜版，本作可从同一个随机种子反复构建底版。[The Printed Image in the West: Mezzotint](https://www.metmuseum.org/essays/the-printed-image-in-the-west-mezzotint)
- 鲁珀特亲王用带齿工具形成平行排线，又用滚轮做点状肌理。不同方向的工具能在同一表面留下可辨的结构，据此把刀行与齿距分开建模，并用旋转 90° 的测试检查方向性。蛾翅的纹样由独立磨光场形成。[The Great Lansquenet or Standard Bearer](https://www.metmuseum.org/art/collection/search/359770)
- 国家美术馆对约翰·马丁试印的描述指出，一束光从厚云的缺口落向人物。灯塔作品把单束光放在水平海岸上，把盐雾、光束和灯室反光分到不同状态，读者能看到亮部逐次出现。画面及程序蒙版均为本项目原创。[Joshua Commanding the Sun to Stand Still](https://www.nga.gov/artworks/124846-joshua-commanding-sun-stand-still)

可复查的验收、试片和运行记录见 [V0](evidence/V0.md)、[V1](evidence/V1.md)、[V2 字体修复](evidence/V2.md)、[V3 同位试印比较](evidence/V3.md)和[灯塔印次清单](evidence/low-water-edition.json)。代码、配方与原创样张采用 [MIT License](LICENSE)。NumPy 使用 BSD-3-Clause 许可证，Pillow 使用 HPND 许可证，按各自发行包保留原许可。

[独立复验](../_lab/batches/20261201-af1d1e5384/reviews/P10-final.md) · [本批运行验证](../_lab/batches/20261201-af1d1e5384/verification.md) · [批次交付报告](../_lab/batches/20261201-af1d1e5384/report.md)
