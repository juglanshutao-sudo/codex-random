# OrbitCover · 拼板印刷工坊

把格子轮廓和手头的多格拼板写成一份 JSON。OrbitCover 穷举铺法，输出可印的 A4 题面、答案页、机器可读解集和判定记录。作者可以调整轮廓再出一题，也可以在发布前发现第二种解。

**先试《The Tidal Gate》。** 七块拼板覆盖 24 格，转动与翻面均允许。把[题面](examples/tidal-gate/puzzle.svg)打印为 A4 纵向，用铅笔在框内画出拼板边界。完成后对照[答案页](examples/tidal-gate/solution.svg)。题面上字母对应库存中的形状，数量写在每种形状旁。

## 运行与再创作

只需 Python 3.10+ 标准库，在本目录运行。每次为新版本选择一个新输出目录。

```sh
python3 orbitcover.py compile examples/tidal-gate.json --out /tmp/orbit-tide-01
python3 orbitcover.py compile /tmp/orbit-tide-01/source.json --out /tmp/orbit-tide-02
python3 orbitcover.py compile examples/glass-arcade.json --out /tmp/orbit-glass --max-solutions 2
python3 -m unittest discover -s tests -v
```

编辑 [原稿](examples/tidal-gate.json) 中的 `board` 或 `pieces`。所有图案均为等长字符串的矩形，`#` 表示占用，`.` 表示空格。从左上角起，x 向右、y 向下。棋盘允许凹陷、洞和不相连的岛。每块拼板至少含两个通过边相连的格。每副原稿明确指定能否翻面，四个四分之一转角始终可用。

```json
{
  "version": 1,
  "title": "A Small Window",
  "board": ["###", "###"],
  "reflections": false,
  "pieces": [
    {"name": "Square", "shape": ["##", "##"], "count": 1},
    {"name": "Domino", "shape": ["##"], "count": 1}
  ]
}
```

转换后形状相同的条目合并为一个库存数量。上例有两种铺法，方块分别靠左、靠右。整题的坐标固定，旋转整版产生的不同位置各算一解。每块必须使用，格子恰好覆盖一次。输入可含 1–64 条库存行，合并后最多 12 种拼板，每个图案至多 24 × 24。题面按比例缩放到单张 A4，细长图案可以放大打印。

## 读懂解数

|字段或文件|用途|
|---|---|
|`certificate.json`|原稿摘要、合并后的字母/名称/数量、搜索边界、已找到的解数及判定|
|`solutions.jsonl`|每行是一种完整铺法的 JSON 数组，记录字母及其绝对坐标。两个同形副本互换不会多出一行|
|`puzzle.svg` / `solution.svg`|空白题面及第一种已找到的解。找不到见证时只输出题面|
|`source.json`|保留原名称和分组的完整编辑源，可直接重新编译|
|`unique` / `impossible`|穷尽搜索后分别恰好一解或零解；面积不符也能直接证明零解|
|`multiple`|至少两个见证；读 `exhaustive` 判断计数是精确值还是下界|
|`inconclusive`|到达时间、节点或解数上限，且目前见证不足两个|

`--max-nodes N` 限制展开节点，`--timeout S` 限制放置生成与搜索的秒数，`--max-solutions N` 在找到第 N 个解时立即停止。三个选项默认均不设限。例中的 `--max-solutions 2` 足以否定唯一性。即使上限为 1 时一个见证碰巧位于最后一个分支，程序仍报告未证实唯一。大量铺法会产生大量 JSONL；作者只需排除多解时可以用两解上限。无效原稿以状态 2 退出。编译器在临时目录写完一套输出后发布，拒绝覆盖已有目录。

## 机制与验收

将每种拼板平移到同一原点，生成允许的旋转及镜像，以规范化的坐标元组去重。对棋盘上的合法平移建立按格索引。运行时选择可用放置最少的空格，每个分支恰好放入一个覆盖该格且还有库存的拼板，以位掩码记录空格。面积守恒保证完整覆盖会恰好耗尽库存。固定的选格顺序使每种完整铺法只有一条搜索路径，同形副本不需要人为编号。

最易出错的是形状对称性、同形重复计数和被截断的唯一性判定。V0 中 2×3 的三副多米诺有 18 个带标签排列、3 个几何铺法。V1 已测试手性不等、别名合并、孔洞、穷举一解、三种中断和无解。运行记录和版本映射见 [阶段记录](evidence/stages.md)。

## 使用依据与技术参照

一位拼题者展示了自行生成的五格骨牌题并询问其他人如何求解；评论需要澄清是否允许重复、旋转与翻面，回答者用分支枚举解释覆盖。它为明确库存规则及提供可复核答案提供了具体实例，不能估计需要本工具的人数。[问题与回答](https://puzzling.stackexchange.com/questions/116131/how-to-solve-this-pentomino-puzzle/116134)

|查阅的一手文档|面向本作的对照与范围|
|---|---|
|[BurrTools 0.6.0 · Defining Puzzles](https://burrtools.sourceforge.net/gui-doc/DefiningPuzzles.html)|以拼板集合与目标形状建题。OrbitCover 实现可重开的二维原稿和固定库存，BurrTools 还描述带颜色、分组等复杂约束。|
|[Polyform Puzzler · FAQ](https://puzzler.sourceforge.net/docs/FAQ.html)|对照自由形与单面形区别，以及格子、拼板、合法位置到精确覆盖矩阵的映射。本作使用带计数器的棋盘索引。|
|[SageMath · Tiling solver](https://doc.sagemath.org/html/en/reference/combinat/sage/combinat/tiling.html)|文档中的 3×2 方块加多米诺恰有两解，提供可在本作重跑的外部例子。Sage 还支持高维及更广的变换设置。|

上述三项均阅读了在线文档，未安装对应软件。项目归属 `/root/p16`，批次 `20261201-5abd1a`。历史图版和版画项目制作图形，本项目的交付核心是给定库存及目标格子的精确铺板计数、见证与成套题面。

## 复核与整版对称

```sh
python3 orbitcover.py audit examples/tidal-gate
python3 orbitcover.py audit examples/long-gallery
```

`audit` 重新读取原稿，匹配摘要，逐行检查每个见证的形状、手性、库存、覆盖、重叠和重复，并核对判定。若证书声明穷尽，复核器用另一种遍历独立重算总数。它每次选择坐标序最小的未覆盖格，只枚举以该格为最小格的候选形状；按剩余格子和库存记忆化。编译器则从合法放置最少的格起步。两条路径共享原稿解析和形状规范化。通过外部的四格、五格骨牌形状数及已知棋盘解数检验这部分公共逻辑。

复核器还按保持棋盘轮廓的整版变换来分组。原稿允许翻面时考察旋转与镜像，单面题只考察旋转。有效变换须把整个可用格集合映射到自身。即使允许翻面，也不把棋盘形状的对称数直接用作除数；个别铺法自身可能对称。`class_sizes` 给出“观测到的类大小 → 类数”。受限搜索仅报告已见证的类，`class_count_exact` 为 false，`recount` 为 null。复核时需在内存中保存已见证铺法集合，适用于能够容纳该解集的机器。

[《The Long Gallery》](examples/long-gallery.json) 是经典 3×20 五格骨牌盘。一份每种的库存给出 8 个固定棋盘解，四种棋盘变换归并为两个等价类，每类含四解。复核器独立重算得 8。这与 David Goodger 的二维五格骨牌解表相符。[公开基准](https://puzzler.sourceforge.net/docs/pentominoes.html) · [复核原始输出](evidence/v3-gallery.json) · [答案页](examples/long-gallery/solution.svg)

题面和答案页在 Linux 上用 Inkscape 转为 PNG 后读取检视；没有实际纸张印刷记录。复核覆盖原稿与解数、见证几何及对称分类。它不为搜索耗时、节点统计和 SVG 字节的来源出具认证。

[独立产品评审](evidence/p16-review.md)记录了两项 V1 缺陷、V2 修正后的复验，以及 V3 对称分组及伪造唯一性证书的检查。
