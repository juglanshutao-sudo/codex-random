# Threadletter

逐格画一个字，让画笔一笔走完每个相连的字岛。输入是一套原创或自定义的点阵字模，输出是一幅有物理尺寸的可绘制 SVG、一份逐边行笔清单，以及本次用到的字模。成品示例「TIDE」包含四条连续路径。

![由导出的 SVG 光栅化的 TIDE 版样](evidence/tide.png)

## 试印一个版本

在本目录使用 Python 3.10+，无需安装第三方包。输出路径须是已有父目录下的新目录。

```sh
python3 threadletter.py TIDE my-edition --seed 503
python3 threadletter.py 'TIDE A.' another --subdivide 3 --cycles 0.32 --pitch 1.25
./verify.sh
```

打开导出的 plate.svg，按 100% 打印或导入保留路径顺序的绘图软件。线宽是网格间距的 0.33 倍；上纸前按钢笔粗细调整 pitch。设置 cycles=0 生成完全无环的树，cycles=1 恢复所有相邻边。subdivide 决定每个像素被细分成几乘几的小格；同一个种子与相同输入、同版本 Python 将产生相同行笔顺序。软件不控制实体设备。

## 创作自己的字

复制 examples/alphabet.json，给每个字符画等宽的行。井号为有墨格，点为空格。每个字可有不同尺寸，不超过 32×32。顶端对齐，文字中的普通空格会推进字距。默认字匣含 T I D E A O L R 和句点。例如下面是双岛字形。

```json
{"◇":[".#.#.","##.##",".#.#."]}
```

```sh
python3 threadletter.py '◇◇' diamonds --font my-font.json --seed 12
```

格与格仅在共享边时相连。孤立点产生四分之一格长的短笔。每个字岛的原始边与巡游顶点均列于 score.json，坐标转换为毫米用 margin_mm + pitch_mm × 网格坐标。清单记录抬笔次数和岛间直线空移距离，排除设备寻原点及归位。glyphs.json 保留此版所需字形，可再次用作输入。

## 路线与限制

深度优先随机生成森林，并恢复指定比例的剩余边。树的闭合巡游必须各边走两遍。含环的图上，为奇度顶点配对并复制最短路，然后用 Hierholzer 算法走增广多重图。最多 14 个奇点时对子集做精确匹配，更多奇点时使用确定性的最近匹配并公开标记，无最短保证。最多 15000 活跃格。路径只沿图边运动，故可能沿已上墨线条回描。在 SVG 里每个岛是一条路径，渲染无法展示重走次数，可查清单。实体设备的加速、纸张吸墨及驱动端自动重排未经测量。

立项依据、实读的 vpype、HersheyTextJS、NetworkX 参照和差距见 [DESIGN.md](DESIGN.md)。含原创字形、图形和实现，未复制参照资源。版样采用 Inkscape 光栅化。可在 [示例版次](examples/tide/) 中核对 SVG 与 JSON。迭代和检验见 [STAGES.md](STAGES.md)。
