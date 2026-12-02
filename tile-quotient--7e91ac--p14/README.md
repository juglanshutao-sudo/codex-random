# Tile Quotient · 环面彩砖对称分类器

同一块彩砖换个角作起点，抄出来的方格就可能不同。把 [原稿](examples/medallion.tile) 和 [转印稿](examples/turned.tile) 排成首尾相接的周期图案，下面的命令会找出一条可以重做的映射。第三份 [错版](examples/counterfeit.tile) 只交换了两格，颜色的用量完全一致，却无法靠平移、旋转和翻面得到。

## 在两张砖样上做实验

需要 Python 3.10 或以上，全部命令在本目录运行。每份输入是一个纯文本矩形，每个可打印、非空格 ASCII 字符代表一种固定颜色，换行分行。可以把下列例子的第二行某格换色，再运行比较命令。

```sh
python3 -B tile.py compare examples/medallion.tile examples/turned.tile > match.json
python3 -B tile.py verify examples/medallion.tile examples/turned.tile match.json
python3 -B tile.py apply examples/medallion.tile r90 2 3
python3 -B tile.py compare examples/medallion.tile examples/counterfeit.tile
python3 -B tile.py analyze examples/diagonal.tile
```

在原稿上执行见证 `r90 2 3`，依次得到下列两份格子。坐标从左上角的 (0,0) 起算，先绕这个格点顺时针转四分之一圈，再向右移两格、向下移三格，出界的格子绕到对边。举例说，原稿 (1,0) 的 B 将落在 (2,0)。[正例回执](evidence/match.json)

```text
原稿      转印稿
ABAC      ADBD
ADBE      CBAD
CACE      EECA
BDDA      CAAB
```

错版的比较回执包含两个规范形，逐行读至 (2,0)，分别出现 B 和 C。相同轨道上的图案必有相同规范形，因此这构成一份可重复检查的否定证据。verify 对肯定证据只走一次指定变换，对否定证据重新算完整规范形或核对形状。`compare` 的两种数学结论都以 0 退出；`verify` 核对一致返回 0，内容不符返回 1，非法输入或非法见证返回 2。[反例回执](evidence/difference.json)

## 把一张砖样的对称列全

`analyze` 返回 (宽, 高)、轨道的字典序最小图案、到该图案的直接变换、全部稳定变换及轨道大小。对角花纹的四个纯平移是 (0,0)、(1,1)、(2,2)、(3,3)。它既没有非零的纯水平周期，也没有非零的纯垂直周期。加上四种带平移的反对角镜像，8 个动作能固定原图。全群含 128 个有效动作，故轨道大小为 16。一个固定图案的所有有效动作合称稳定子。[对角花纹原图](examples/diagonal.tile) · [完整分析](evidence/diagonal.json)

宽 w、高 h 的坐标按各自的模数运算。所有见证都从源格指向目标格；先作下表的线性操作，再加上 dx、dy。apply 接受正规化的位移 0 ≤ dx < w、0 ≤ dy < h。对宽高不同的图案，比较保留既定行列方向；宽高交换后视作不同规格。颜色名按字符精确匹配。

|操作|线性部分 (x′, y′)|形状|
|---|---|---|
|id|(x, y)|全部|
|r180|(−x, −y)|全部|
|flip-x|(−x, y)|全部|
|flip-y|(x, −y)|全部|
|r90、r270|(−y, x)、(y, −x)|方形|
|diag、anti|(y, x)、(−y, −x)|方形|

**为什么 2×2 的群阶是 8？** 在模 2 的坐标里，−x 与 x 相同。用每个矩阵在坐标环上的四个系数作为签名，先合并实际格点置换相同的线性操作。然后遍历平移。原点的去向唯一确定平移量，所以不会再次重复。2×2 共有 32 个名义组合，只有 8 种不同的格点置换；1×1 只有一种。输出分别给出 formal_motion_count 和 group_order。实际检查了全群的每个元素，选最小像并保存所有固定原图的动作。由轨道与稳定子定理，群阶除以稳定子阶就是轨道大小。若存在多个直接见证，返回按表中方向、dx、dy 的顺序发现的首项。

## 验收与实现范围

```sh
python3 -B spike.py
python3 -B -m unittest -v
python3 -B tile.py analyze examples/diagonal.tile | cmp - evidence/diagonal.json
python3 -B tile.py verify examples/medallion.tile examples/counterfeit.tile evidence/difference.json
```

独立裁判从实际格子出发，每次滚动一步、反转行列或交换轴，用队列追踪直到无法产生新图案。它和正式版的矩阵枚举走不同的计算路径。测试逐张检查 1×1、4×1、3×2、3×3 的全部二色图案，对比最小代表、轨道大小、稳定子的每个动作与规范化见证，并用格格不同色的样本核对有效置换数。对 3×3 共 512 张图得到 26 类。CLI 回归覆盖行尾、文件限额、异形、证据篡改及错误退出。[V0 原始数据](evidence/v0.txt) · [V1 测试记录](evidence/v1-tests.txt)

单边最多 64 格、面积最多 1,600 格。设 N 为格数、K 为有效线性操作数（至多 8），共有 KN 个候选动作，朴素字符工作量上界 O(KN²)。实现按需滚动行并复用行字符串，不保存整个轨道；稳定子列表在单色图上可长至 KN。这里处理固定周期盒和固定色标，较大的重复拼块、允许变换色标或使用斜切变换属于其他等价关系。

## 研制记录

批次 20261201-7e91ac，P14，类别 G。读者既可在终端检验自己写的砖样，也可在 Python 中调用 analyze、compare、apply 与 verify。难点一是 1 格、2 格周期会让名义对称合并，难点二是同一图案的规范化变换与两张图案之间的直接映射方向容易混淆。带唯一标签的格点和单步坐标例用于分别核对这两点。

|阶段|目标和实际变更|验证|余项|
|---|---|---|---|
|V0|编写生成元队列闭包，验证薄矩形和小方格的轨道|二色图分别得到 2、6、13、26 类|不能随格数穷举所有着色|
|V1|实现有效群、稳定子、规范形、正负比较证据及核验命令|5 项测试，通过全部 594 张小砖的独立对照及两份样例证据回放|等待独立评审，尚无大规模着色计数|

## 查阅参照与许可证

- SageMath 的命名置换群手册把正方形对应的二面体群写为阶 8 的 D₄。此处采用其 2n 阶记号，并额外处理动作在短周期格子上的核。实现限于方格所需的有限等距变换。[SageMath Named Permutation Groups](https://doc.sagemath.org/html/en/reference/groups/sage/groups/perm_gps/permgroup_named.html)
- GAP 第 41 章的 RepresentativeAction 给出把一个对象送到另一个对象的群元素或失败信号。本项目按该接口含义输出能逐格回放的变换，并为不同轨道保存规范形差异。实现未使用 GAP 的回溯或群链算法。[GAP Group Actions §41.6](https://docs.gap-system.org/doc/ref/chap41.html#X81CCD2E083394BFF)
- McKay 与 Piperno 的 nauty/Traces 项目介绍用规范标记比较等价类，说明可对线性表示择极值。这里选择按行 ASCII 字典序最小的砖样，利用已知且很小的群穷举；一般图同构所用的分割细化未移植。[Nauty Traces Introduction](https://pallini.di.uniroma1.it/Introduction.html)

上述资料于 2026-12-01 查阅。程序、样例与测试为本项目原创，只使用 Python 标准库，遵循 Python 的 PSF 许可运行。资料链接用于解释方法，未复制第三方代码与图像。

### 分类整个颜色空间

V2 将文件和 Python 接口的行表示统一校验；输出的 canonical 数组可以直接作为 analyze、compare、verify 的输入。V3 的 `python tile.py count 3 3 2` 计算给定宽、高、固定颜色数的全部等价类。它逐个分解不同格点置换的循环，保留循环数直方图，并用 Burnside 引理对固定着色数取平均。颜色允许缺席，颜色名保持区分。3×3 双色格有 512 幅原图、26 个等价类。七项测试通过，四种格形及色数与全部着色逐张归类对照。[计数证书](evidence/count-3x3.json) · [独立审查](reviews/)
