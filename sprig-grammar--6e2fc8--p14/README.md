# 枝谱版画机 · Sprig Grammar

把一块刻模、一组可互相调用的规则和一个种子印成实体尺寸的 SVG。每次印制都会保存当时的文法、种子、用量统计和校验值，方便隔日重印、调参和比较。三个原作分别探索枝梢分叉、潮带相位和重复字模。

![盐地树丛、夜潮与活字三个实印预览](prints/proof.jpg)

[盐园 · Salt Orchard](prints/orchard/seed-23.svg)　[夜潮 · Pelagic Transit](prints/pelagic/seed-23.svg)　[窑字 · Kiln Type](prints/kiln/seed-23.svg)

## 一分钟印一套

在本目录使用 Python 3.10+。印制、重放和测试只用标准库。以 CPython 3.12.14/Linux 生成随附样张。

```sh
python sprig.py examples/salt-orchard.sprig my-orchard --seeds 23,41
python sprig.py my-orchard/source.sprig my-reprint --seeds 23,41
python -m unittest discover -s tests
```

浏览器、Inkscape 或其他 SVG 查看器可直接打开 `my-orchard/seed-23.svg`。在支持实体尺寸的程序中，以 100% 打印此作应为 150 × 190 mm。用系统打印机对话框选择合适纸型，关闭适合页面缩放。数字样张已经实际光栅化，本次未进行物理印刷。随附 [版次记录](prints/orchard/edition.json) 列出两个种子的图形数和各自的 SVG SHA-256。

**试刻**　复制 `examples/salt-orchard.sprig`，把 `limit twig 7` 改成 `limit twig 5`，保留种子 23，选新目录再印。样张会从 711 个印记降到 150 个，最高枝梢也变得疏朗。再修改 `ink sun` 的 RGB 值，只换日轮与果实的墨色。编译器遇到错误会给出诊断，已有版次会被保留。

## 读写一张刻谱

```text
title Three cuts
paper 90 60 #f5ead6
ink soot #203e37
shape blade M 0 0 Q -7 -6 0 -12 Q 7 -6 0 0 Z
start page
limit shoot 3
rule page 1
  call shoot 25 42 40 1.3 1.3
rule shoot 3
  mark blade soot
  call shoot 0 -11 20 .8 .8
rule shoot 1
  mark blade soot 0 0 -30 .7 1
  call shoot 0 -10 -30 .9 .8
```

| 写法 | 作用 |
|---|---|
| `title WORDS`、`paper W H #RRGGBB`、`start RULE` | 各写一次。纸面左上为原点，x 向右，y 向下。宽高 1–2000 mm。 |
| `ink NAME #RRGGBB` | 命名不透明墨色。 |
| `shape NAME …` | 一个可重用的实心刻模，可含多个轮廓。绝对命令 M/L/Q/C/Z，每个操作数用空格分开。奇偶填充可刻出孔洞。 |
| `rule NAME WEIGHT` | 开始一个候选规则体，允许空体实现自然终止。相同名字的候选按正整数权重抽选一次，如 3 和 1 分别占 3/4、1/4。声明会结束上一个规则体。 |
| `mark SHAPE INK [x y angle sx sy]` | 在当前调用的位置印一个刻模；省略五项时使用单位变换。 |
| `call RULE [x y angle sx sy]` | 在嵌套局部坐标中执行下一条规则。先写先画，后印覆盖先印。 |
| `limit RULE N` | 限制单条祖先路径中该规则同时活跃的次数，范围 1–64。兄弟分支各自获得相同上限。 |
| `// …` | 行注释或行末注释。允许向后引用。大小写有别。 |

局部点先缩放，再按角度旋转，最后平移到父坐标；再沿祖先坐标向外合成，即 `world = parent × translate × rotate × scale`。正角度在纸面上顺时针，负缩放产生镜像。例如父框 `12 20 90 2 3` 内的子框 `4 5 0 1 -1` 将子点 `(1,2)` 映到纸面 `(3,30)`。SVG 使用深度优先遍历顺序，只有存在多个候选的规则消耗随机数。改动分支形状可能改变后续抽选。

## 检查裁切与输出套色正片

终端会报告完全超出纸面的印记数和可能出血的印记数。版次文件的 `page_fit` 记录全量分类计数，以及最先遇到的八个有疑问的印记，包括规则、文法行号、形状名和毫米范围。程序求出控制点的局部包围盒后，将四角按实际输出矩阵映到纸面；曲线、孔洞和填充一定在此包络内。包络贴近边界时，可能出血的图形可以完全位于纸内。作者可以保留有意出血，诊断不改变图形。

```sh
python sprig.py examples/kiln-type.sprig my-press --seeds 23 --separate
```

![四块实际导出的黑白正片与同坐标彩色校样](prints/registration.jpg)

`seed-23.svg` 是原始裁切尺寸。额外的[带定位彩样](prints/kiln/seed-23-registered.svg)和[各墨正片](prints/kiln/edition.json)统一向四边多出 5 mm，各有四个共同十字标。按同一倍率输出，使用十字对准不同墨版。黑色表示该单色版着墨，白色表示留空。依创作顺序把其他墨色在此版上挖空，保留覆盖关系、曲线路径的孔和同色回印。纸色由承印纸提供，原作里显式命名的墨仍会出片。此为互斥的不透明套色设计，没有模拟透明叠色、陷印、套准误差和色域转换。

可选的 `python verify_press.py my-press --seed 23` 以 Inkscape 1.4 和 Pillow 13 光栅化输出，将各版覆盖率重组成 RGB，与彩样逐像素比较。此命令是外部渲染复核；正常印制与测试无需这两个工具。四墨实际校样在 4 像素/mm 下比较了 435712 个裁切内像素，无抗锯齿的 411346 个像素全部一致，其余像素最大通道误差为 1/255。每套版额外限制为 500000 个印记与出片数的乘积总量（含定位彩样）。

## 版次与边界

每版存一份 `source.sprig`、一份 `edition.json` 和每种子一张 SVG。`expanded` 是实际进入的规则数，`pruned` 是深度或局部次数达到上限而略去的调用数；`actions = expanded + pruned + marks`。在相同编译器和运行时上，使用原始文法、种子和原参数可逐字节重印。版次目录须是新路径，只有全部种子成功才会发布。

`--depth` 默认 32、上限 64。`--budget` 默认每张 30000 个调用与印记、上限 100000。达到深度上限的分支正常收束；超出工作量预算会令整版失败。支持 1–32 个不同的无符号 64 位种子。刻谱最多 512 KiB。坐标输入绝对值至多一百万，累计矩阵系数绝对值至多一万亿。范围适用于小型矢量版画；页面外的图形会被页面边缘裁切。颜色为 RGB，输出没有 ICC 或实物套印补偿。

项目类别 D，作者路径 `/root/p14`，目录 `sprig-grammar--6e2fc8--p14`。对比项目、来源、验收和迭代记录见[工作室记录](STUDIO.md)。
