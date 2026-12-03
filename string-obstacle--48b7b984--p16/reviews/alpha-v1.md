# Alpha 独立评审 · 弦与单边支柱

review_alpha，2026-12-03 UTC。冻结 `64d4f4094815b0ce9dddb16e91e8cc5b050e26de`，evidence/grid.csv SHA-256 `498c1191318a9f3b576e3ea79967ea7dd68194bfd1ee8918386f5a4c6f1c17d2`。从快照根目录运行 `python -B verify.py` 与 `python -B string_lab.py examples/spike.json --oracle`。零载 r=(4/3,0,0)，裁剪的 r=(2,−1,0)，裁剪虽每个互补积皆零，仍违反了第二柱反力符号。实跑含异端高、异刚度、1–8 内点与枚举上限。

SWU 论文以一维变分不等式及有限元说明定端弦与障碍；PETSc ex9 采用二维半球障碍和已知解析解校验离散误差；fdrtool 源码按区间长度加权斜率并省略共线折点；Noor 与 Tirmizi 原摘要明确处理弹性障碍的有限差分。实现采用柔度坐标、独立 KKT 枚举与承重标签，其比较对象与这些来源相容；其中 PETSc 的连续误差实验和弹性支承参数不属于此离散模型。[SWU](https://ejournals.swu.ac.th/index.php/sej/article/download/2223/2265/7286) · [PETSc](https://petsc.org/release/src/snes/tutorials/ex9.c.html) · [fdrtool](https://raw.githubusercontent.com/cran/fdrtool/master/R/gcmlcm.R) · [Noor 与 Tirmizi](https://www.sciencedirect.com/science/article/pii/0893965988900900)

H1 的 768 个配对行只有 640 个互异配置，有限格点只检验实现；正刚度固定端给严格凸性，而包络修正的左右斜率差给反力及互补，构成设计域内的一般解释。裁剪负反力的 H2 有具体可重算反例。零载与均布改变同一例的不同柱状态，可以隔离载荷的作用。未发现与这些结论冲突的数据。

**V3 差距。** README 只把第三柱从悬空到承重定位在 1/4 与 3/8 之间，遗漏了可精确求解的临界轻触。独立由自由节点平衡，尖峰样例均布载荷 q≤1/3 时第二、三内点为 2/3−q、1/3−q；1/3≤q≤1 时为 (1−q)/2 与 0；q≥1 时均为零。第三柱在 1/3 恰轻触，第二柱在 1 恰轻触。新增 `python -B reviews/alpha-check.py` 逐分数比较 CLI、枚举与手算的六例，包括两临界及邻近分数，全部相等。可为参数化输入输出完整临界载荷、左右结构及 KKT 证书，提供比固定采样曲线更强的可复核结论。结论限定于点约束线性弦，未测试连续接触误差。[脚本](alpha-check.py) · [结果](alpha-results.txt)
