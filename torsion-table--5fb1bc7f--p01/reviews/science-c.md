# 独立科学评审 C · 矩形扭转

## V1　登记数值可复现

冻结提交 `da7fa96433d707cdf5a793b7d5309c0334a7e4b5`，以 `git archive 提交:项目目录` 解到个人临时目录。Linux x86_64，Python 3.12.14，NumPy 2.3.5，SciPy 1.17.0。项目根目录运行：

```sh
python cli.py sweep --out /tmp/torsion-review-sweep
python verify.py
OPENBLAS_NUM_THREADS=1 python reviews/science-c-evidence/probe.py /tmp/torsion-review-sweep
```

全量 48 工况的 192 行原始表及汇总与冻结版本逐字节相同，6 项自测通过。另从零边界连续矩形 Poisson 方程的双正弦展开求 J，两轴各取 700 个奇模；12 个宽厚比与项目奇项级数之差介于 3.26×10⁻¹⁰ 和 6.20×10⁻⁸（相对值）。两种独立级数均有截断，双级数仅检验这一级精度。64 段全表最差值 0.0793077% 出现在正方形。另取宽厚比 1.37、12.8、31.125，用导出的场和实际网格再次积分，四项 J 与原报告相对差小于 3×10⁻¹⁶；同时核对负载荷和零载荷。

**登记结论通过。** 进一步的决策问题在于指定了容差但尚需选定误差对象。宽厚比 12.8、扭矩 1 N·m 时，薄带 J 高估 5.1788%，扭转角仅低估 4.9238%；相同杆件改成零扭矩，相对转角误差为空。对于单独以转角 5% 为容差的用户，交点约在 12.605，J 的交点约在 13.2352。V1 已正确标注登记主结果为 J，未发现反例推翻 H1、H2、Q1。V3 可让用户分别求指定角度或刚度误差的交点，用 12.8 双侧判例及零载荷的不可定义状态检验。签署范围为数值与公开 CLI，未做实物扭转。

[完整输出](science-c-evidence/v1-probe.txt) · [扫描及自检](science-c-evidence/v1-run.txt) · [冻结与重跑哈希](science-c-evidence/v1-hashes.txt)

## V3　最终冻结版本独立复验

**判定：通过。** 完整冻结提交 `8f565fb5fa9028ab486bea2c2fe9b12326919980`。独立归档后重跑默认扫描、三个项目验证程序及 V1 自拟场积分。192 行原始扫描与 V1 的哈希相同。12.8∶1 的两种决定与原反例相符；负载荷 5% 下薄带 J 和转角的合格下限分别为 13.2352264524、12.6049775481，零载下转角为未定义。

另用奇项 ζ(5) 精确和减去快速衰减修正独立重算，通过公共 CLI 在 5%、0.002%、10⁻⁶%、125% 四级容差与正、负、零载下核查每条适用曲线的 7,001 个宽厚比及每个跨界夹区两端的符号。0.002% 下 Green 刚度有两段合格区间 [2.66546934, 2.77390115] 和 [13.07406312, 32]；10⁻⁶% 时仅余 [2.71367637, 2.71372962]。原评审提出的交点决策差距在登记域中已解决。

在独立归档副本的项目根目录执行（Python 3.12.14）：

```sh
python cli.py sweep --out /tmp/torsion-v3-retest && python verify.py && python verify_selection.py && python verify_engineering.py
python reviews/science-c-evidence/v3-independent.py
```

[项目复验](science-c-evidence/v3-run.txt) · [独立输出](science-c-evidence/v3-independent.txt) · [原始数值哈希](science-c-evidence/v3-hashes.txt)
