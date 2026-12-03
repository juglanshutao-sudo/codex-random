# 哪个控制点不能省

自画的 A 有两个闭合轮廓。折掉横梁的位移后，横梁会低 44 个字体单位。运行一次就能看到哪个点先出错、是哪两个邻点给出了这个值，以及还原整条轮廓至少要保留几个点。

![字腔 A 的当前位移和最少锚点叠印校样](demo/aperture.png)

## 运行与检查

在本目录运行。CLI 只用 Python 3.10+ 标准库。stdout 给出逐点推导，两个导出选项可独立使用。

```sh
python3 -B contour.py examples/aperture.json --svg /tmp/aperture.svg --json /tmp/aperture.json
python3 -B contour.py examples/aperture.json --drop 1:1
python3 -B contour.py examples/turnback.json --tolerance 10
python3 -B contour.py examples/opentype-fig5.json
```

在 A 的外缘，第 7 点的前后显式点为 5、0。两点原始 Y 都是 0，Y 位移也都是 0，所以第 7 点推得 0，目标却是 44。X 位移为 105，恰好正确。全轮廓可从 10 点压到 4 点。下标按 0 起算，展示的一组是 `[0, 2, 5, 7]`，四组最短方案均包含 `[0, 5]`。已有三点不足以达标。字腔独立求解，三点全部必留。在第二条命令中，去掉轮廓 1 的第 1 点会保留原始目标供比较。可重复传入 `--drop`。[逐点记录](evidence/v1-cli.txt) · [可放大样张](demo/aperture.svg) · [结构化报告](demo/aperture-report.json)

## 换成自己的点

每个输入描述单个简单字形的一个元组。按轮廓实际点号排列 `contours[].coords` 和 `deltas`，闭环由程序连接。每条轮廓 1–64 点，每份输入 1–16 条轮廓。

|字段|取值与作用|
|---|---|
|`coords`|整数对数组，保存默认字形坐标|
|`deltas`|等长的整数位移对数组，双轴一起显式或一起设为 `null`|
|`target`|可选的全量整数位移对，显式点必须与之吻合。若 `deltas` 全有值，程序自动以删除前的整表作为目标|
|`tolerance`|非负十进制字体单位，默认 0，最多六位小数，上限 65535。两轴组成的欧氏距离小于或等于容差即通过|
|`title`、`contours[].name`|可选的输入及轮廓名称|

坐标与显式位移使用 16 位有符号整数。输入应由使用者提供元组的原始、未缩放位移。只有稀疏列表时仍给出逐点还原，误差和最优解留空。SVG 按点号画直线控制多边形，可看同一控制点移动前后的位置。曲线的 on/off-curve 标志、phantom points、轮廓渲染、复合字形、二进制字体读写与字节打包均在模型范围外。[稀疏输入示例](examples/sparse.json)

报告中的 `first_failure` 遵循每个轮廓的点序，`max_error_squared` 保留精确平方距离，`max_error` 是便于阅读的浮点平方根。非常数分数显示为约分字符串，如 `"21/2"`。`optimal` 从全体目标点挑选，`deletion_only` 仅从仍显式的点挑选。两者都返回一个按字典序选出的最优集合、最优解数及每个最优解共同包含的点。已有目标而只删不可行时，后者为 `null`。两个量可以区分“示例选了这个点”和“每种最优选择都要这个点”。

## 为什么能证明最少

1. 先单独验证空集与所有单点集。空集给整条轮廓零位移，单点集给整条轮廓相同平移。
2. 对每对不同点 `a → b`，沿原始点序走到 `b`，可跨过末点。若开弧上每点仅靠两端就可达标，这条有向弧可用。逐轴判定使用原坐标，允许端外钳定和同坐标冲突归零。
3. 至少两锚点的可行集合按升序串起来，相邻两点之间必是可用弧，末点也必须能闭回首点。反之，这些弧覆盖整个轮廓，可逐段还原。枚举集合最小下标作首点，在升序有向图上动态规划求最短路径，再验证闭合。每个集合只有一个最小下标和一条升序路径。
4. 路径同长时加总方案数、交叠必留位的位掩码，并保留字典序最小的见证。求解只在更换首点后合并已闭合的路径。推导及门槛判定均用有理数。预计算至多检验三次数量级的点，之后每个首点至多检查二次数量级的转移，见证路径的复制另计。

## 实验结果

**反例。** “只要还有某个点能删，就反复删第一个，直到不能删”为可证伪基线。固定种子生成的 160 条小轮廓中，此法有 17 次留下更多点。一个四点反例中，贪心结果为 `[1, 2, 3]`，而 `[0, 2]` 足够。相同测试中，fontTools 4.61.1 的现成优化结果有 6 次在点数或可行性检查上与精确解产生差异；原始报告保留第一个输入和双方结果。其还原函数在 704 个被比对的点上与本实现一致。[原始输出](evidence/v1-oracle.txt)

**有限样本观测。** 折返锯边的十点位移交替变号。容差 0 时十点全要；容差 5、7、8、10、13、15 时最少保留点数依次为 9、8、7、5、2、0。最后一档整条轮廓的零位移已经达标。每个整数容差都用外部还原穷举了 1,024 个子集。这是该输入在抽样容差上的阶梯，其间还可能有非整数临界值。[原始输入](examples/turnback.json) · [扫描表](demo/turnback-sweep.csv)

**复验。** 只运行基础测试无需安装依赖。比较实验另需 fontTools，记录版本为 4.61.1。外部浮点实现核对时给边界留出 `1e-10` 单位，核心求解器严格比较有理平方距离。

```sh
python3 -B -m unittest -v
python3 -m pip install fonttools==4.61.1
python3 -B risk_probe.py
python3 -B verify.py
python3 -B verify.py --sweep
```

## 生产字体中，两套锚点可以完全错开

Roboto Mono 的 H 一共有 12 点。字重从默认 400 走到 700 时，原 gvar 元组只给 p1、p3、p5、p7、p9、p11 写入显式位移。校样左图使用字体中的点集，右图只保留六个偶数点。两边都恰好还原 FreeType 的全部 12 个位置。穷举 4,096 个子集，有 322 个可以零误差还原，只有这两组最短。因而“至少留六点”可以与“没有任何一号点必须留”同时成立。这个结论只覆盖 H 的该正向元组。[实际校样](demo/roboto-mono-h.png) · [原始输入](examples/roboto-mono-h.json) · [逐点与穷举记录](evidence/v3-production.txt)

样本取自固定提交的 Roboto Mono，字形 U+0048，gvar 元组索引 1，归一化 wght 区域 (0, 1, 1)。坐标和稀疏点集直接从 glyf、gvar 转录，完整目标取 FreeType 2.13.2 在 400、700、无缩放无 hinting 时的坐标差。fontTools 4.61.1 单独实例化峰值字重，得到相同坐标。记录保留原文件 SHA-256 和 OFL 1.1 许可。默认验证只需 fontTools 和随附的 JSON。[固定来源](https://github.com/google/fonts/tree/b01086459d9d41ece904d39155b93f7bd3a676f2/ofl/robotomono) · [许可](examples/RobotoMono-OFL.txt)

```sh
python3 -B contour.py examples/roboto-mono-h.json
python3 -B production_probe.py
```

要从原字体重新生成输入，可在有网络的环境中执行以下命令。两个导入器只用于核查样本，平时运行 CLI 不需要它们。

```sh
python3 -m pip install fonttools==4.61.1 freetype-py==2.5.1
curl -fL 'https://raw.githubusercontent.com/google/fonts/b01086459d9d41ece904d39155b93f7bd3a676f2/ofl/robotomono/RobotoMono%5Bwght%5D.ttf' -o /tmp/p14-roboto-mono.ttf
python3 -B production_probe.py --font /tmp/p14-roboto-mono.ttf --export /tmp/roboto-mono-h.json
```

## 再删一个真实目标点，剩余点却恢复达标

独立评审提交的四点输入中，初始保留 p0、p1、p3，容差是 1。此时 p2 的目标 X 位移为 3，p1、p3 给它插出的位移是 1.5，误差 1.5。删掉 p1 后，p1 和 p2 共同使用 p0、p3 作邻点，分别推得 1 和 2，各自误差恰为 1，都达标。受限求解器在删除前即可找出唯一的修复方案 `[0, 3]`。这说明当前配置已经超差时，仍有必要检查它的子集。两次还原均经独立安装的 fontTools 核对。[输入](examples/deletion-repair.json) · [删除前](evidence/v3-repair-before.txt) · [删除后](evidence/v3-repair-after.txt)

```sh
python3 -B contour.py examples/deletion-repair.json
python3 -B contour.py examples/deletion-repair.json --drop 0:1
```

## 参照与来源

- OpenType 1.9.1 的 gvar 章节给出按元组和轮廓处理、在首尾寻找最近显式点、各轴独立判定的规则。将规范图 5 中的坐标与显式位移录入小例，得到中点位移 `(21/2, −57)`。这里 X 插值，Y 夹到低端。字腔 A 和锯边是自画或构造样例，生产字体 H 的来源见下文。[规范](https://learn.microsoft.com/en-us/typography/opentype/spec/gvar#inferred-deltas-for-un-referenced-point-numbers) · [图 5 输入](examples/opentype-fig5.json)
- fontTools 的 `iup_contour` 接受带空值的逐点数组。此处直接调用独立安装的库重建每个候选子集，避免把自写还原器当作穷举真值。其优化器另作现成工具基线，它围绕字体工作流实现含强制点及有限回看的动态规划。本项目将点数、所有最优解和必留点用于小轮廓解释。[fontTools 实现](https://fonttools.readthedocs.io/en/stable/_modules/fontTools/varLib/iup.html)
- 固定版本的 FreeType 在 `tt_interpolate_deltas` 里区分一锚点平移和首尾两端的补算，在 `tt_delta_interpolate` 里通过 `FT_DivFix`、`FT_MulFix` 调整坐标。同坐标异位移时保留原坐标，对应本模型该轴的零位移。项目与之核对控制流；定点舍入、region scalar 和 hinting 后栅格结果需要完整引擎另测。[FreeType 固定版本源码](https://skia.googlesource.com/third_party/freetype2/+/75b84313cfdf806ca67b58ad8c7bdbe8d72209d0/src/truetype/ttgxvar.c#3916)

[开发与验证记录](HISTORY.md) · [独立审查状态](REVIEW.md)
