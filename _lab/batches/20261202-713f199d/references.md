# 16 项作品的价值依据与参照

核查日期为 2026-12-03。按登记号 P01–P16 核读原始说明、研究记录和实验入口。五项实用与创作工具有公开工作流可追溯，即 P05、P07、P08、P09、P13。P05 还有实际纠错案例。其余项目以论文中的可复现实验、教学问题、规则体验或艺术表达说明价值。下文标出原作者的查看方式、参照对应的具体能力，以及本次复核补读的材料。[V4 第 5.2–5.4 节](../../../Codex_自主研发实验室_项目说明书_v4.md) · [16 份原始登记](briefs/) · [批次需求研究](demand.md)

## 工程与科研

**P01 退水步长。** 研究线性调蓄的水量守恒、非负性和雨峰漏采。HEC-HMS Clark 模型技术手册给出库容与段均出流，Szilágyi 的解析递推给出步长与库容系数之比的正性界，Langtangen 的衰减方程展示了符号振荡与幅度增长的区别。本项目在同一组入流下量出端点、段平均、体积及漏峰，独立复验专门覆盖精确阈值两侧。[项目参照与适用范围](../../../reservoir-step--713f--p01/README.md) · [复验](reviews/P01/reproduction-final.md) · [USACE](https://www.hec.usace.army.mil/confluence/hmsdocs/hmstrm/transform/clark-unit-hydrograph-model) · [Szilágyi](https://doi.org/10.3311/PPci.11141) · [Langtangen](https://hplgit.github.io/INF5620/doc/pub/H14/decay/html/._main_decay003.html)

**P02 一个坏测点。** 研究变异函数估计量在清洁、单点污染和连续块污染下各自的误差。Cressie–Hawkins 原论文提供鲁棒估计的变换；SciKit-GStat 文档说明估计公式，GSTools 论文式 15、16 用半变异表述，便于独立识别两倍因子。项目用 200 条配对剖面检验预登记假设，并比较把突变看作误差与看作信号的不同结果。[预登记](../../../lag-contamination--713f--p02/protocol.md) · [原始参照及结论](../../../lag-contamination--713f--p02/README.md) · [原论文](https://doi.org/10.1007/BF01035243) · [SciKit-GStat](https://scikit-gstat.readthedocs.io/en/latest/reference/estimator.html) · [GSTools](https://gmd.copernicus.org/articles/15/3161/2022/)

**P03 褶皱罗盘。** 研究褶皱展开百分比能否被磁方向约束。Tauxe 与 Watson 提供特征值方法和复合转动的歧义；PmagPy 的倾斜校正算例和整站重抽给出数值标定；《Essentials of Paleomagnetism》附录 B 提供层面、走向与赤平投影约定。研究包实测同产状及近走向的退化，再用跨剖面转动反例展示可辨的峰亦可能偏离植入真值。[原始研究与全部出处](../../../fold-compass--713f--p03/README.md) · [复验](reviews/P03/reproduction-final.md) · [Tauxe–Watson](https://doi.org/10.1016/0012-821X%2894%2990006-X) · [PmagPy](https://pmagpy.github.io/PmagPy-docs/documentation_notebooks/PmagPy_calculations.html) · [Essentials 附录 B](https://pmagpy.github.io/Essentials-JupyterBook/appendix-b/)

**P04 等容极限。** 研究逆流换热器近等热容率工况的浮点有效度。EnergyPlus 是工程关联式参照，ht 的文档及源码提供直接分式与平衡分支，Python 的 math 和 decimal 说明用于高精度同输入对照。负责人核读了 ht 源码。本地重建的 245 个主工况、18 个对照与 28 条网格记录区分了算法误差和物理近似。[原始比较与边界](../../../capacity-limit--713f--p04/README.md) · [独立数据](reviews/P04/reproduction-final.md) · [EnergyPlus](https://bigladdersoftware.com/epx/docs/8-8/engineering-reference/heat-exchangers.html#plant-loop-fluid-to-fluid-heat-exchanger) · [ht 源码](https://ht.readthedocs.io/en/latest/_modules/ht/hx.html) · [Python expm1](https://docs.python.org/3/library/math.html#math.expm1) · [Decimal.from_float](https://docs.python.org/3/library/decimal.html#decimal.Decimal.from_float)

## 有公开工作流的五项工具

**P05 重测哪一段。** Groaning Cave 测量档案的实际复查发现过方位反读和抄录错误；可观察的改善是在勘误工单中找到原始行，并知道哪几段凭当前观测无法区分。Survex 定义字段、单位和方向，Compass Find Blunders 与其历史案例示范追错，Walls 的 Loop Systems 提供网络回路分析对照。[项目工作流与三份参照](../../../traverse-witness--713f--p05/README.md) · [现场案例](https://www.fountainware.com/compass/Documents/BlunderDetection/Blunder_Detection.htm) · [Survex](https://survex.com/docs/manual/datafile.htm) · [Compass](https://www.fountainware.com/compass/HTML_Help/Project_Manager/findblunders.htm) · [Walls 手册](https://texasspeleologicalsurvey.org/software/walls/Walls_manual.pdf#page=137)

**P07 轮廓对位。** 字体母版插值要求轮廓及起点相应。Glyphs 手册给出路径次序的修正流程；UFO 3 GLIF 定义读写契约；fontTools interpolatable 诊断轮廓兼容性。项目在真实 DejaVu Sans 的 B 字母上调整内孔并复核；负责人还实际运行了本机 fontTools 检查器，生成双母版字体和中间实例。[项目操作、样例与参照](../../../glif-correspondence--713f--p07/README.md) · [Glyphs](https://handbook.glyphsapp.com/interpolation/) · [GLIF](https://unifiedfontobject.org/versions/ufo3/glyphs/glif/) · [fontTools](https://fonttools.readthedocs.io/en/latest/varLib/interpolatable.html)

**P08 返始排练路书。** MuseScore 的用户手册记录 D.S.、Fine、Coda 的记谱与播放设置。本项目为排练者输出每次演奏所对应的原小节和跳转原因。W3C MusicXML 分开描述声音指令与反复记号，music21 Expander 提供小节映射，Verovio 提供演奏次序的展开对照。三个参照的文件、数据层次和支持边界详见项目表。[项目参照与验证](../../../score-awake--713f--p08/README.md) · [MuseScore 工作流](https://handbook.musescore.org/notation/repeats/jumps-and-markers) · [W3C](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/sound/) · [music21](https://music21.org/music21docs/moduleReference/moduleRepeat.html) · [Verovio](https://book.verovio.org/advanced-topics/expansions.html)

**P09 双面试印台。** ShuffleKit 的家庭试印教程明确提出纸张翻边及正背对位。Boardssey 展示双面或折叠拼版，Cardforge 说明正背模板及变量限制，PnP2PDF 提供共用或专有牌背、裁线与预览。本项目把四角测量写入可再打开的补偿工单。负责人比较的是公开印制流程，实体打印误差仍取决于用户设备。[逐项需求与对照](../../../duplex-proof--713f--p09/docs/research.md) · [ShuffleKit](https://shufflekit.com/tutorials/print-at-home) · [Boardssey](https://learn.boardssey.com/tools/pnp-cards-layout) · [Cardforge](https://github.com/PIWEEK/cardforge) · [PnP2PDF](https://github.com/Dannoster/PnP2PDF)

**P13 变格定弦谱台。** MuseScore Scordatura 插件实际提供源谱、目标谱及两套定弦间的转写，公开页面本次可读。ViolinFingering 的文档给出整句指法成本和状态，MusicXML string 规定从高弦起算的编号。本项目让编配者比较同一双音的定弦、手距与弦号，导出的分谱保留成对追溯能力。批次原调研另列两条论坛实例，负责人未能独立打开；本次复核其中一条也未能打开。此处需求依据取可访问的插件工作流。[项目研究](../../../open-string-atlas--713f--p13/studies/research.md) · [批次前期记录](experience-research.md) · [MuseScore 插件](https://musescore.org/en/project/scordatura) · [ViolinFingering](https://github.com/knoguchi/violin-fingering) · [MusicXML](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/string/)

## 教学、游戏与艺术

**P06 判别式约化台。** 价值是让数论学习者用整数换基证书理解并检验真等价。三份官方手册均在本次复核重新打开。SageMath BinaryQF 的约化算例校核结果，PARI/GP 的 qfbredsl2 同时给出型与整矩阵，Magma ReducedForms 列出各本原类的代表。项目用独立证书读取和完整类表核验教学目标，聚焦正定整二元型。[价值、三例与实际差距](../../../discriminant-desk--713f--p06/README.md) · [原登记](briefs/P06.json) · [SageMath](https://doc.sagemath.org/html/en/reference/quadratic_forms/sage/quadratic_forms/binary_qf.html) · [PARI/GP](https://pari.math.u-bordeaux.fr/dochtml/html-stable/Arithmetic_functions.html#qfbredsl2) · [Magma](https://magma.maths.usyd.edu.au/magma/handbook/text/373)

**P10 隔石跳棋。** 玩家的选择是同向连续跳几步、何时停手、能否给自己保留下回合。三份来源本次重新打开。Berkeley GamesCrafters 给出限制开局与行棋规则；LetsKonane 明写每次跳后可停且不能拐弯；Bishop Museum 说明黑卵石、白珊瑚棋与无法继续移动时的胜负。规则来源对起手范围有差异，项目明示采用 Berkeley 版本，另提供合法棋谱及残局全树核查。[规则取舍、视觉来源与验证](../../../gap-jump--713f--p10/README.md) · [GamesCrafters](https://gamescrafters.berkeley.edu/games.php?game=konane) · [LetsKonane](https://letskonane.com/rules) · [Bishop Museum](https://blog.bishopmuseum.org/culture/pohaku-of-hawaii/)

**P11 粉孔转印图版。** 三张原创蛾稿让观众比较针孔、落粉及双版偏移。三个参照均来自英国国家美术馆，内容分别是工艺术语、圣凯瑟琳的底稿研究、骑士之梦的技术目录。本次重开三页，目录明确对照图 4 的红外图与图 5 的大英博物馆针孔纸稿；工艺的后续液态描线超出数字留粉工序。归档可区分三份资料，也可辨认其共同出版机构。[逐来源工艺对照](../../../powder-cartoon--713f--p11/README.md) · [Pouncing 词条](https://www.nationalgallery.org.uk/paintings/glossary/pouncing) · [圣凯瑟琳研究](https://www.nationalgallery.org.uk/research/publications/studying-raphael/studying-raphael-drawings-and-cartoons) · [骑士之梦馆藏目录](https://www.nationalgallery.org.uk/paintings/catalogues/plazzotta-and-henry-2022/the-dream-of-a-knight)

**P12 线轴幻盘。** 作品让观看者比较纸盘正反面轴线、转动投影与曝光叠像。英国科学博物馆藏品提供纸盘与观看装置的对照，美国国家公园管理局活动单说明对向贴合与双绳步骤，弗吉尼亚科学博物馆的图纸标明对轴线。项目输出印盘、对位图与数字动画；绳张力及实物装配属于不同的检验条件。[三个参照和制作边界](../../../twine-disc--713f--p12/README.md) · [馆藏](https://collection.sciencemuseumgroup.org.uk/objects/co18292/thaumatrope) · [NPS](https://www.nps.gov/articles/make-a-thaumatrope.htm) · [Virginia 制作图](https://smv.org/documents/238/Science_Museum_of_Virginia_Make_a_Thaumatrope.pdf)

**P14 整数格换基账本。** 价值是教学与可复算证书。SymPy 源码给出变换分解，负责人实际以其接口对照 300 个矩阵；SageMath 示例校核矩形、零维与左右矩阵方向；FLINT 接口区分一般、对角与模算法。本项目保留完整的整数行列操作，展示如 diag(6,10) 为何还需变为满足整除链的 diag(2,30)。[三项具体对照与实测](../../../unimodular-ledger--713f--p14/research.md) · [SymPy 源码](https://github.com/sympy/sympy/blob/1.14.0/sympy/polys/matrices/normalforms.py) · [SageMath 矩阵](https://doc.sagemath.org/html/en/reference/matrices/sage/matrix/matrix_integer_dense.html) · [FLINT](https://flintlib.org/doc/fmpz_mat/snf.html)

**P15 禁模式排列工坊。** 价值是学习组合计数、生成器和位置见证间的关系。SageMath 手册给出避免 132 的完整四阶集合，Permuta 示例给出包含下降对的具体位置，Bean 等给出经典 123 避免类的 Catalan 计数。项目分别对照完整集合、索引证书和 0–9 阶计数，能识别光看总数时互相抵消的错收与漏收。[逐份参照及对应测试](../../../forbidden-orders--713f--p15/evidence/research.md) · [SageMath 排列](https://doc.sagemath.org/html/en/reference/combinat/sage/combinat/permutation.html) · [Permuta](https://pypi.org/project/permuta/) · [Bean 等](https://cs.uwaterloo.ca/journals/JIS/VOL20/Bean/bean2.html)

**P16 最后一块版。** 《过汊》在同一条横版上表现鹭的三个连续动作。作品的观看线索是纸白、逐次覆盖的墨色和中途消失的凸面。负责人记录了三份原始参照。Christine Koch 说明系列图像的墨序和定位，Sherrie York 的四次印刷示例说明每一刀保护早先墨色，克利夫兰艺术博物馆的《灯下静物》（1984.61）区分图像、纸张尺寸和版次状态。三份页面均在本次复核中重新打开。读者可把项目的刻版镜像与同阶段的成品对照。[作者三份参照与对应检查](../../../last-block--713f--p16/docs/references.md) · [立项价值](briefs/P16.json) · [构图设计](../../../last-block--713f--p16/docs/design.md) · [成品工序册](../../../last-block--713f--p16/output/folio.pdf) · [Koch](https://christinekoch.com/reduction-linocut-prints/) · [York](https://www.sherrieyork.com/reduction-linocut-process) · [馆藏 1984.61](https://www.clevelandart.org/art/1984.61)

- Christine Koch 的《Sea Ice Studies》以一组连续景观说明颜色次序、各刀保留面积和各印次的定位要求。可据此对照《过汊》的连续画面以及共用的墨序。[Koch 的系列与工艺说明](https://christinekoch.com/reduction-linocut-prints/)
- Pip Matthews 逐步说明《Little Creatures – Squirrel》的图稿转移、镜像方向、实体定位导条及先刻去的纸白。可在项目的镜像刻版单和逐色试印中分别找出同一位置。[Matthews 的制版过程](https://pipmatthews.com.au/pages/reduction-linocut-process)
- Rachel Newling 以三色《Weightless》说明每一刀保护哪一层既有颜色、最终木版只剩最后色层，以及纸张套印失准会损失部分版次。对应本项目的不可逆掩模、末版与套准偏移；软件的纸墨数值来自数字模型。[Newling 的减版作品与工艺](https://www.rachelnewling.com/about-the-art)

P16 的 Matthews 与 Newling 两份额外工序材料由本次横向复核于交付阶段直接阅读，与负责人原有的三项参照分别标明。以上艺术、游戏及教学项目的参照支持其表达或知识价值。需求配额依据来自前列五项的具体工作流。
