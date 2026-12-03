# 改一格，改哪一行？
Pixel Retrace 是一个可以反向编辑的离线像素纹样语言。给纹块盖三次章，改中间灯的一格，系统找出哪些源码修改能实现它。灯的作者可以逐格查看连带变化，带走仍然能运行、能继续修的源文件。

![三盏灯](evidence/before.svg)

## 动手玩
需要 Python 3.9+，使用标准库。命令在本目录执行。坐标从左上角的 (0,0) 算起。

```sh
python3 retrace.py render examples/lanterns.loom
python3 retrace.py trace examples/lanterns.loom 9,2
python3 retrace.py solve examples/lanterns.loom --want 9,2=b
python3 retrace.py solve examples/lanterns.loom --want 9,2=b --pin 15,2 --pick fork/b --write my-lantern.loom
python3 retrace.py render my-lantern.loom --svg my-lantern.svg
sh verify.sh
```

橙色字符为 c，青色为 b。第三条命令列出源码 diff、变色格坐标与改前改后墨色，以及完整重算图。未钉住右灯时有三个选择。

|补丁|改动源码行|改变格数|效果|
|---|---:|---:|---|
|literal/b|1|3|三盏灯的同一个局部坐标一起换色|
|shade/b|1|15|中间灯所有用 c 的位置换色|
|fork/b|10|1|复制灯版，只让中间灯使用新刻版|

钉住 (15,2) 后剩两种。上面的命令选择第三种，得到下图。恢复原图可以再次运行原始样本。输出路径必须是新文件。机器调用可加 `--json` 获得原图、候选源码、diff、逐格变化及拒绝计数。

![单格变化](evidence/after.svg)

**另两道题**。运行 `python3 retrace.py trace examples/tide.loom 3,2`。在该点两次水平镜像鱼的印迹重叠，后画的垂直镜像浪花获胜。在 (2,2) 浪花是透明孔，能追到鱼。运行 `python3 retrace.py solve examples/seal.loom --want 5,1=r --want 7,3=r`。右印章原有颜色映射，要求两个远角同色会筛掉只改一点的候选。背景空处 `--want 0,0=b` 没有可编辑纹块来源。把目标本身钉住会报告约束冲突。

## 程序语义
每项单占一行。空行与独占一行的 `//` 注释允许出现在纹块中。声明可前向引用。重复名称、重复映射与越界实例编号报错。

```text
ink 字母 #RRGGBB
canvas 宽 高 背景墨色
tile 纹块名
...等宽的墨色行...
end
draw 调用名 纹块名 X Y 次数 横步长 纵步长 翻转
swap 调用名 实例序号 另一纹块名
shade 调用名 实例序号 输入墨色 输出墨色
```

每个墨色用唯一的小写英文字母和唯一 RGB 表示。点表示透明。画布 1–64 格，纹块最大 32×32，调用重复 1–64 次。实例从 0 编号。先选 swap 后的纹块，在其包围盒内翻转（`-`、`x`、`y`、`xy`），再按起点与步长定位。shade 对纹块原始墨色只查表一次。按 draw 书写顺序、同一 draw 的实例序号递增顺序覆盖。超出画布的像素裁剪。来源栈从底至顶，包含原始源码行、局部坐标、调用与放置原点。`same_visible_literal` 列出整图仍由同一纹块字面量绘制的格。

## 逆向求解的承诺
选取第一个尚未满足的目标作为锚点，取当前可见纹块格。枚举三类单次修订：用任一已声明的不透明颜色改这个字面量；复制整个有效纹块、改一格并重绑本实例；增加或重写本实例对原始墨色的映射。已有颜色映射可能让多个不同的输入字面量都满足一个输出目标，因此会实际试过所有颜色。每项写回文本、重新解析、执行、逐格比较所有目标和钉子。其余格的变化计入连带数，输出按改动或新增的实体源码行数、连带格数、ID 依次升序。源码不同而图像相同的候选都保留。行数计量假定一个纹块行或指令各占一行。

结论仅适用于上述三类单步编辑。移动、增删图层、擦透明、改画布背景或组合两步编辑均在搜索域外。已满足时返回零编辑状态。最多 65,536 个源码字符，展开绘制预算 32,768 个纹块格。重写源码统一用 LF 和结尾换行。输入错误进程返回 2；合法查询无解返回 0，JSON 的 reason 解释原因。源码与输出不含可执行脚本。SVG 是静态逐格导出。

## 参照与检验
- Sketch-n-Sketch 展示由输出操作推导源码变换，其小修改与大重构的区分启发这里限制搜索域。Pixel Retrace 枚举离散文本补丁并量化受影响格。[项目与论文](https://ravichugh.github.io/sketch-n-sketch/)
- Maniposynth 的 OCaml 工具用具体运行值、断言与合成连接编辑。钉子将一个旧像素值变成反向编辑必须保留的断言。[作者的 artifact 与操作说明](https://maniposynth.org/)
- Context Free 用有名规则和变换生成图案。这里用有限重复和非递归纹块保留图章复用，并增加可见来源、遮挡记录与逆向重放。[解释器源码](https://github.com/MtnViewJohn/context-free)

[迭代与验证记录](ITERATIONS.md) 包含可重放的手算反例、随机交叉验证、样本覆盖和边界。本项目面向学习与纹样实验；尚未进行创作者用户研究。实现、样本纹样、说明及生成的 SVG 均为本项目原创，采用 [MIT](LICENSE)。

### 记录与重放连续编辑

`paths.py record` 把每一步目标和单步候选写成可验证的路径。钉子全程保持，已经完成的目标也从下一步开始锁定。输入和每次改动都带源码 SHA-256、分格颜色与差分，重放从原始源码重新求解并核对全部检查点。输出必须使用新路径。

```sh
python3 paths.py record examples/ribbons.loom --pin 2,0 --step 0,0=b fork/b --step 4,0=c fork/c --out my-path.json
python3 paths.py replay examples/ribbons.loom my-path.json --write my-ribbons.loom
python3 retrace.py render my-ribbons.loom
```

结果从 aaaaaa 变为 baaaca，两步分别只改变一个像素。[记录实例](evidence/v2/two-ends.json)

### 自动寻找两端改色的路径

```sh
python3 search.py examples/ribbons.loom --want 0,0=b --want 4,0=c --pin 2,0 --depth 2 --keep 8
python3 search.py examples/ribbons.loom --want 0,0=b --want 4,0=c --pin 2,0 --pick 7 --out branch7.json
python3 paths.py replay examples/ribbons.loom branch7.json --write branch7.loom
```

搜索依次尝试**每个**未满足的目标作为当前锚点，生成真正能在这一步满足该目标的源码修订。维持全部钉子和尚已满足的目标，直到所有目标成立或耗尽深度。原始的单步 `retrace.py solve` 仍可单独使用。这里的“穷尽”只指维护这些不变量的路径，移动纹块、暂时破坏目标、绕道去改无关点不在域内。

本例两个编辑次序均可行。在 6 次锚点展开中共试 54 个编辑提案，得到 8 条达到目标的源路径。修改 2 行的两条会带动 2 个邻格；修改 5 行的四条带动 1 个邻格；修改 8 行的两条均无连带变化。两次序即使画面相同，也可能留下不同的源码和哈希。排名按沿途改行总数、终图连带格数、步骤数、步骤内容排序。每个输出含检查点可重放，候选较多时只保存排名最前的 `--keep` 条，完整路径计数另列。[完整解](evidence/v3/search.json) · [零连带变化](evidence/v3/zero-collateral.svg)

`--depth` 范围 1..4，`--budget` 范围 1..256。每一预算单位是一次“从一个状态展开一个未满足的目标”；另列实试单步提案总数。预算仅 1 时，第一次展开找到两个下一步，尚未走到终点，`stop=budget`。若深度 1、预算充足则确实走遍单步域，`stop=domain_complete_within_depth` 且无解。最多 10 个目标、64 个钉子、32 条返回路径。[耗尽预算的原始结果](evidence/v3/partial.json)

## 本次交付的复验依据

独立保存并重开八条双目标修补路径，得到四幅可区分终图，全部保留中间两处锁点。 受验版本 `68a7c6b89a66`。[source 复验](../_lab/batches/20261202-7ab3684e07cb/reviews/P13/source/V3.md) · [批次复现入口](../_lab/batches/20261202-7ab3684e07cb/README.md)
