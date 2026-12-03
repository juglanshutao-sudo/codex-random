# 楔积演算本

给一个平面贴片读出三维空间里的面积形式，沿贴片上一条直线再读一次，最后还剩什么？[示例算本](examples/surface.json)从两个一次形式出发。它们的楔积有两项恰好抵消，剩余面积在贴片坐标下成为 **5/4 du∧dv**。把贴片限制到直线后，面积消失，附加的零次读数 **2/3** 仍在。[九个单元的结果](evidence/demo.txt)

## 运行与改写

进入项目目录，使用 Python 3.10 或以上。运行算本、看某个单元的每一项，或核验随项目保存的完整证书。

```sh
python3 -B run.py run examples/surface.json
python3 -B run.py run examples/surface.json --trace area
python3 -B run.py run examples/surface.json --trace on_sheet
python3 -B run.py verify examples/surface.json evidence/surface-certificate.json
python3 -B -m unittest discover -s tests -v
```

把示例另存为 `my.json`，将 `patch.matrix` 第三行的 `"1/2"` 改为 `1`。这使贴片在 z 方向的伸长量加倍。再次运行时面积应为 5/2，直线上的零次读数仍为 2/3。可为修改后的算本导出并独立复算每个单元。

```sh
python3 -B run.py run my.json --json > my-certificate.json
python3 -B run.py verify my.json my-certificate.json
```

## 可编辑算本

- `spaces` 把空间名映射到有序的基名列表。例中 `ambient` 的基为 `["dx","dy","dz"]`。基名以列表顺序为准，允许零维空间 `[]`。
- `maps` 给出线性映射。若 `F.from=U`、`F.to=V`，矩阵 `A` 有 `dim V` 行、`dim U` 列，作用于列向量。第 i 行就是 F* 对 V 的第 i 个一次基的替换式，结果属于 U。因此例中的三行依次说明 dx=du+dv、dy=2du−dv、dz=dv/2。
- `cells` 按顺序求值，每个 `id` 唯一。单元引用前面的 `id`。系数支持 JSON 整数和引号包住的整数、分数，例如 `"-3/7"`。输入次序、相同基多次出现、不同次数混合，都由程序处理。
- 每个空间支持 0 至 8 个基。一个完整算本累计最多 50,000 条运算记录。稠密高次运算须考虑中间展开规模，稀疏输入可直接保留到下一步。

| 操作 | 字段 | 结果 |
|---|---|---|
| `form` | `space`, `terms` | 按 `[系数, 有序基名数组]` 逐项加入。空基名数组表示标量，空项列表表示零形式 |
| `wedge` | `left`, `right` | 同一空间两个单元的有序楔积 |
| `add` | `left`, `right` | 逐项加到同一空间里，可形成混合次数 |
| `grade` | `input`, `degree` | 投影到指定非负次数，超出维数即为零 |
| `pullback` | `input`, `map` | 从映射的目标空间拉回到源空间 |

## 如何核算一次抵消

示例的 α=dx/2+dy，β=dx+2dy+dz。跟随 `--trace area`，先看 (dx/2)∧(2dy)，它给 dx∧dy 加 1。稍后 dy∧dx 需换序一次，给同一基片加 −1。两次累计为零。dx∧dx、dy∧dy 则各自在展开时就遇到重复基。终值仅有 (dx∧dz)/2 和 dy∧dz。

拉回这两项时分别取矩阵的第 1、3 行及第 2、3 行。对应的二阶子式为 1/2 和 1，面积系数即 (1/2)(1/2)+1=5/4。下一个映射两行都只有一个坐标 dt，所有面积项都有重复因子。零次项对应空乘积，拉回系数维持为 2/3。

引擎用位掩码表示基片。两个掩码的交集给出重复基。每个右侧置位之上有多少个左侧置位，就要交换多少次。拉回逐行代入一次形式，每引入一个新因子就按基片合并，最后汇总来源基片的贡献。JSON 证书中的 `stage` 标明所处的原始项、代入因子或最终汇总；`before`、`delta`、`after` 是这一阶段中单个基片的局部累计。空形式和无可乘的两项允许空轨迹。[计算代码](wedge.py) · [完整证书](evidence/surface-certificate.json)

`verify` 还会从原始算本重新做一次计算。它用基序列的相邻换位和有理数高斯消元，按行列子式逐个给出拉回系数；带证书运行时还会逐字段比较整份轨迹。改写任何一个逆序数也会使校验失败。[独立系数算法](oracle.py) · [测试](tests/test_notebook.py)

## 三项参照与实现范围

| 参照 | 核对点与差距 |
|---|---|
| [SymPy 的 WedgeProduct](https://docs.sympy.org/latest/modules/diffgeom.html#sympy.diffgeom.WedgeProduct) | 阅读其按置换符号反对称化的实现；又在本机用 SymPy 1.14.0 直接把示例作用于两种顺序的基向量，得到 5/4 和 −5/4。SymPy 支持系数随点变化，这个算本处理常系数有理形式。[复现实验](tests/sympy_reference.py) · [读数](evidence/sympy.txt) |
| [SageMath 的 ExteriorAlgebra.lift_morphism](https://doc.sagemath.org/html/en/reference/algebras/sage/algebras/clifford_algebra.html#sage.algebras.clifford_algebra.ExteriorAlgebra.lift_morphism) | 文档把生成元按列送入目标空间。将其例子的矩阵转置为本算本的坐标映射，可复算其二次基的三个系数 −1、−1、1。测试用同维数另加了两行成比例的退化映射。SageMath 还能使用一般交换底环。 |
| [Macaulay2 的矩阵外幂](https://macaulay2.com/doc/Macaulay2/share/doc/Macaulay2/Macaulay2Doc/html/_exterior_sppower_spof_spa_spmatrix.html) | 该页展示了 4×5 矩阵的二阶外幂及相乘保持性。这里从指定形式出发，沿反方向计算拉回，将每阶子式和逆序展开对照。算本支持数值有理矩阵，未提供符号多项式矩阵。 |

## 开发与验证记录

| 阶段 | 可复现变化和实测 | 尚有限制 |
|---|---|---|
| V0 | 先用三对二阶行列式直接计算示例三维面积与贴片面积，运行 `python3 -B tests/v0.py` 得到 0、1/2、1 和 5/4。[V0 输出](evidence/v0.txt) | 固定样例，仅涵盖两个一次形式 |
| V1 | 加入五种可组合单元、结构化轨迹与独立子式核算。八项测试覆盖源与目标维数分别取 0 至 5 的 36 种矩阵形状、36 组分次交换律、结合律、分配律、单位元和一形式自乘，还检查拉回与楔积、映射复合相容以及篡改证书。示例 9 个单元、32 条轨迹全部复核。 | 每次保留完整轨迹，高阶稠密输入可能达到算本记录上限 |

批次 `20261202-4870ed28` · 项目 P14 · 作者 `/root/p14`。[机器入口](project.json)
