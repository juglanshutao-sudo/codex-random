# 玑镂车床 · Rose Lathe

在同一张纸上，每刻完一圈，把花轮推进几度。《夜螺》的浅绿色网面因此翻向不同方向，金色内环沿另一种节奏追上它。改一个传动比，就能改变笔返回起点前绕行的圈数。

![夜螺的实际渲染](prints/nocturne.png)

| 版画与矢量原版 | 构图与调试入口 |
| --- | --- |
| [夜螺](prints/nocturne.svg) | 深色方幅。将外层 9/2 的传动比改为 9，观察线条从两圈回程变为一圈。 |
| [两潮](prints/two-tides.svg) | 暖纸上两簇独立花轮在中间重叠。移动第二组中心可以改变两色相遇的位置。 |
| [种匣](prints/seed-bank.svg) | 九枚样片排成方阵。从左上开始数花瓣，对比叶数、起始相位和逐刀推进量。 |

## 制作一张自己的版

在本目录运行，使用 Python 3.10 以上版本与标准库。三个 JSON 配方都可以独立编辑和复刻。

```sh
cp recipes/nocturne.json my-plate.json
python lathe.py my-plate.json my-plate.svg --report my-cuts.json
python lathe.py my-plate.json pen-lines.svg --bare
python -m unittest -v
```

用矢量编辑器打开 SVG，按原尺寸打印。普通输出带纸色，单刀路径以组组织；用于逐层取线时可加 `--bare` 去掉整页底色。若要复刻预览图，可使用 Inkscape：`inkscape my-plate.svg --export-filename=my-plate.png --export-width=720`。本项目已渲染三张位图，尚无纸上打样或实机刻制记录。

配方的 `paper` 和 `center` 都按横、纵排列，毫米为单位，原点在纸的左上角。每组从 `radius` 毫米的基准半径开始，依次走 `cuts` 刀，每刀增加 `feed` 毫米。每个 `cam` 以字符串 `gear` 给出每转的花轮周期数，`lift` 为带符号的径向振幅，`phase` 为首刀相位角，`index` 为每刀追加的相位角（度）。每组可叠加最多八只正弦花轮。刀尖宽 `tip` 和容差 `tolerance` 均为毫米。检查器会拒绝可能越过主轴、超出纸张或过长的配置，采用各轮振幅绝对值之和作为保守外径界。

## 为什么能闭合，误差怎样追溯

第 j 刀径向波形为 r(t) = radius + j·feed + Σ lift·cos(gear·t + phase + j·index)，其中 t 以弧度计，相位在读入后换算为弧度。二维笔尖轨迹以复数表示为 z(t) = center + r(t) exp(it)。使用约分后的非零振幅齿比之分母的最小公倍数作联合回程转数。重合相位与互相抵消可以使实际最短周期更小。

每个余弦径向项展开成两个旋转项。对任一弧段 h，用全局二阶导上界和中点二阶导模加三阶导上界乘 h/2 二者较小值 M 限制弯曲。线性插值偏差至多 M·h²/8，另计四位小数坐标量化的 0.000071 毫米。界超过容差则对半细分。相位恰好使两端及中点重合的高频波也受导数界约束。SVG 以 Z 关闭末段，每刀周期、段数、误差界及浮点闭合残差存于报告。

| V1 成品 | 刀数 | 线段 | 最大含量化误差界（毫米） |
| --- | ---: | ---: | ---: |
| 夜螺 | 61 | 23936 | 0.029113 |
| 两潮 | 59 | 26074 | 0.035000 |
| 种匣 | 90 | 18793 | 0.034987 |

[V0 核心试验](evidence/v0.txt) 使用 5/3 与 7/2，记录连续六个整转后的偏移，直到共同回程。[V1 测试](evidence/tests.txt) 独立以极坐标公式重算弦内部点，对照含量化误差上界，并覆盖高频漏采、无底色导出、输入拒绝及三件作品逐字节复刻。用 Inkscape 实际打开并栅格化作品，逐图检查中心空隙、边缘留白、交叠色面。测试环境为 Linux，Python 3.12。绘图结果依赖 Python 平台浮点实现，严格的跨数学库字节同一性尚未验证。

## 参照与取舍

- 阅读 Jon Magill 的玫瑰车床实作及纸上打样示例。连续刻线间改变花轮相位的操作决定了本作品的逐刀索引。这里采用理想径向波动，省略摇床枢轴、刀具接触面及金属反光。[Rose Engine Turning](https://ornamentalturners.com/assets/content/RoseEngine.pdf)
- 阅读 LudGar 的 Guilloche Generator 项目说明，对照其可保存参数、线稿 SVG 与实时缩放。本作品用独立配方和物理尺寸发布，适合逐版比较与批量生成。调整须重新运行命令。[Guilloche Generator](https://github.com/LudGar/guilloche-generator)
- 阅读 vpype 的处理模型与单位约定，以可直接检查的线段和分组导出。此处保留创作时的刀序，未进行绘图仪空行程最优化。[vpype Fundamentals](https://vpype.readthedocs.io/en/latest/fundamentals.html)

项目由本批次 P12 负责人原创编程、配方与输出。资料用于机制和工作方式对照，交付文件未复制第三方图形或实现。优先验收物理尺度、可复刻性与曲线均匀度。当前版待独立评审。
