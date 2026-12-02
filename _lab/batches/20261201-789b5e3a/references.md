# 立项时的使用场景与参照摘录

## P05 · DICOM 灰阶映射核查

**需求依据（链接查阅于 2026-12-01）。** 2021-01-15，SimpleITK 使用者报告读取 DICOM 后得到的数值范围与预期不符，询问读取环节是否应用斜率和截距；这直接说明仅看最终图像难以定位映射错误。DICOM 工作组亦曾为 LINEAR_EXACT 与默认 LINEAR 的窗宽规则混淆发布更正提案，最终修订日期为 2014-03-25。[ITK 用户问题](https://discourse.itk.org/t/simpleitk-doesnt-seem-to-apply-rescale-intercept-slop/3768) · [DICOM CP-1316](https://dicom.nema.org/medical/dicom/Final/cp1316_ft.pdf)

- pydicom 的 apply_windowing 指明，存在 modality LUT 或 rescale 时，应先完成该变换再加窗；可按索引选择窗预设。比较单个测试像素时，需把其浮点输出与本项目量化后的显示值放在同一范围。[pydicom 3.0.2](https://pydicom.github.io/pydicom/stable/reference/generated/pydicom.pixels.processing.apply_windowing.html)
- DCMTK 3.6.8 的 dcm2pnm 能从文件选择第 n 个预设窗或第 n 个 VOI LUT，并输出 PGM 或 PNG。它可对照导出的整幅灰阶图，需要记录选取的窗、输出位深和缩放参数。[DCMTK 转换器](https://support.dcmtk.org/docs-368/dcm2pnm.html)
- Cornerstone 将模态和 VOI 两层变换接到显示端，使开发者能把同一图像的交互式显示作为视觉对照。它代表浏览器阅片流程；逐像素的原码、模态值及窗阈值应在本项目输出中另外核查。[Cornerstone 显示管线](https://docs.cornerstonejs.org/advanced/modality-lut-and-voi-lut.html)

**可验证的差距。** 以合成灰阶斜坡逐像素验证有符号存储值、负截距、阈值窗宽 1、分数窗宽及可选窗。默认 LINEAR 使用半单位偏移；LINEAR_EXACT 和 SIGMOID 有自己的函数与宽度约束。窗与表都在同一数据集中时是备选视图。报告应列出支持的传输语法、函数、LUT 和 MONOCHROME1/2 极性，区分映射核查与医学影像判读。[DICOM PS3.3 C.11.2](https://dicom.nema.org/medical/dicom/current/output/chtml/part03/sect_C.11.2.html)

## P06 · Across Lite 字谜文件核查

**需求依据（链接查阅于 2026-12-01）。** Crossword Studio 记录了作者把谜题导成文本、在 Across Lite 打开，再另存为 .puz 交付的制作流程，也会对未写完或答案已变的提示词发出提示。2026-03-19，puzpy 用户另外报告 rebus 字符串表的手工索引容易错一位。这是实际跨工具交接与扩展索引的证据；针对校验失败的发生率尚无统计。[Crossword Studio 导出说明](https://www.crossword-studio.com/helpContent/export.html) · [puzpy #59](https://github.com/alexdej/puzpy/issues/59)

- puzpy 在读取时分别核对整体、头部、掩码和扩展区的校验值，整体不符会抛出格式错误。其社区逆向说明明确指出格子编号和横竖提示的对应关系由棋盘形状推导，同号时先横后竖。可用相同输入对照编号和字节校验。[puzpy 实现](https://raw.githubusercontent.com/alexdej/puzpy/master/puz.py) · [格式说明](https://raw.githubusercontent.com/alexdej/puzpy/master/FileFormat.md)
- Rust 工具 puz.rs 在解析校验异常时给出警告，并公开元数据、网格、提示及若干扩展。它是直接比较对象，可对同一损坏样本比较还能读取哪些区域、警告是否能对应回字段。[puz.rs](https://raw.githubusercontent.com/mwln/puz.rs/main/README.md)
- XWord 为 Across Lite 用户提供交互读题、横竖提示列表、长提示换行与 rebus 支持。它适合对照玩家实际看见的线索及格子，字节偏移和已计算校验值转由文件核查工具呈现。[XWord 使用说明](https://mrichards42.github.io/xword/acrosslite.html)

**可验证的差距。** 构造同一格开启横竖词、首行含黑格、单独损坏网格或提示文本，以及扩展段被截断的文件。逐条核对格子数、编号、方向、提示原文、校验范围、预期和重算值。该二进制布局来自社区逆向；加锁谜底、diagramless、扩展和字符编码应按实测实现声明。16 位校验和用于检错，不能鉴定作者。

## P07 · Glyph Relay · 多字体文本覆盖分配

**需求实证。** 2024-11-20，HarfBuzz 使用者报告渲染出现方框，询问如何检测并切换备用字体。维护者建议在字素簇或 shaping cluster 级别作判断。OpenType cmap 给出的只是字符到默认字形的映射，glyph ID 0 表示缺字，组合与变体另有规则。[HarfBuzz #4949](https://github.com/harfbuzz/harfbuzz/discussions/4949) · [OpenType cmap](https://learn.microsoft.com/en-us/typography/opentype/spec/cmap)

- fontTools 的 getBestCmap 选择一个 Unicode 子表，并返回码点到字形名的映射；格式 4、12、14 的用途有别。可用作单字体解析对照，对实现支持的子表逐一列明。[fontTools cmap API](https://fonttools.readthedocs.io/en/latest/ttLib/tables/_c_m_a_p.html)
- SixLabors.Fonts 提供逐标量 TryGetGlyphs 及扫描文本的示例，用实际缺失字符选择备用家族。该方法适合比较单码点的缺字结果。[覆盖检查示例](https://docs.sixlabors.com/articles/fonts/checkglyphcoverage.html)
- Chrome DevTools（说明更新于 2013-09-27）能显示浏览器渲染实际使用的字体，适合人工比对复杂文本；结果取决于真实浏览器的排版、可用字体及 CSS。[实际渲染的字体](https://developer.chrome.com/blog/devtools-answers-what-font-is-that)
- TMP Glyph Audit 已能检查游戏场景、运行时文案及本地化表，按 TextMeshPro 的备用链报告缺字。独立 SFNT 输入和可导出的连续字体区段才是可进一步验证的交付差异。[审计工具](https://github.com/RizgarOzan/tmp-glyph-audit)

**待验改善。** 对多语短文、组合重音、补充平面字符和无法完整覆盖的簇，核对字簇切分、整簇落在同一字体的规则及缺字位置。cmap 同时含若干码点仍不足以证明连字、阿拉伯字形或 emoji 序列能正确塑形，报告应区分覆盖预测与实际渲染。

## P08 · SGF 围棋变化树复盘

**需求依据（链接查阅于 2026-12-01）。** 2020-06-25，一名 OGS 用户希望导入旧棋谱后直接尝试不同走法，免去逐子摆回棋盘，并追问分支能否保存。社区给出的流程为在导入的 SGF 上创建 review，另加变化与评论。实际问题是回到同一父局面比较多种后续。[OGS 用户与维护者讨论](https://forums.online-go.com/t/load-sgf-into-demo-board-or-put-additional-moves-into-sgf-file-in-the-library/28746)

- BesoGo 可在浏览器中查看和编辑 SGF，支持变化树面板、跳至指定分支路径，也公开列出忽略的属性。可在分叉、空手和评论节点上逐个核对所显示的棋局。[BesoGo 文档](https://raw.githubusercontent.com/yewang/besogo/master/README.md)
- Sgfmill 可解析和重写 FF[4] 围棋记录，并把设子、落子作用到棋盘。它能独立核对重放的盘面，也能检查重复解析后子节点关系是否保留。[Sgfmill 1.1.1](https://mjw.woodcraft.me.uk/sgfmill/doc/1.1.1/intro.html)
- SGFC 是围棋 SGF 的检查与纠正工具，可将 FF[1]–FF[3] 转成 FF[4]；项目主页更新于 2026-06-01。它可为语法诊断提供比较基线，修正文件后须保留修正记录。[SGFC](https://www.red-bean.com/sgf/sgfc/index.html)

**可验证的差距。** 在共享父节点的两条变化中分别运行提子与停着，来回切换时核对兄弟分支的局面、注释、设置子及手数。区分文件中的节点序号与棋局手数，声明集合中多盘棋、棋盘尺寸、贴目和劫规则的支持范围。FF[4] 把内容组织为带属性的变化树，能读写的历史棋谱也可能含按某套规则非法的落子。[SGF FF[4] 规范](https://www.red-bean.com/sgf/sgf4.html)

## P09 · 齿条计分对弈

**体验价值。** 玩家轮流用有方向和间距的齿条锁住共享刻度，逼近本局目标值。下面三种已发行玩法提供可比的数字耗用、互动方式和可读计分，未验证新游戏已经有玩家或偏好群体。

- Shut the Box 的玩家根据骰面翻倒数字，不能再翻时按剩余数字计分。其数字板能直接表示剩余选项，可对照本作占位反馈和终盘核算。[翻牌与计分规则](https://shuttheboxgame.com/pages/how-to-play)
- Repos Production 的 The Number 让玩家同时秘密写三位数，按相同数字处理冲突，得分之后该轮不能再用这些数字。新作采用公开轮流落齿，适合比较玩家能否预判下一次封锁。[发行方规则](https://www.rprod.com/en/press/the-number)
- Gamewright 的 Qwixx 用同一掷骰结果给其他玩家行动机会，按已划数字计分。新作把可用位置放在共同刻度盘上，结算按目标距离；可对照回合说明、所有权和可用动作的显示。[发行方介绍](https://www.gamewright.com/product/Qwixx)

**待验改善。** 用手算局面验证每次覆盖集合、碰撞判定、分值及两方距目标的差；给出一次贪心落齿会让对手更接近目标的具体局面。分别回放平局、锁死和正常结束，核对重放的最终刻度盘。

## P11 · 工况异常复核 · Isolation Forest

**需求实证。** UCI 在 2018-04-25 收录的液压试验台数据来自有控制的实测：在重复的 60 秒工况周期内采集压力、流量及温度，同时改变四种部件的实际状态。它验证了维护人员用多传感器资料评估设备状态的具体问题。原资料包含不同采样频率的多份矩阵，若产品仅输入每周期一行的特征 CSV，需另行提取特征，并记录训练/评估周期及标签的来源。[UCI 液压系统工况数据](https://archive.ics.uci.edu/dataset/447/condition%2Bmonitoring%2Bof%2Bhydraulic%2Bsystems)

- scikit-learn IsolationForest 通过随机选择分割特征与阈值来隔离样本。深度上限处同叶的多个训练点应加叶内期望路径修正。score_samples 的方向与论文原始异常分相反，比较前要对齐排序方向。[scikit-learn 算法 API](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html)
- H2O-3 已有基于随机分割树的检测器及解释异常的教程，可调采样量和树数。适合比较模型级输出与异常排序，产品差距在于小表上可导出的逐树判断路径及人工复核。[H2O-3 Isolation Forest](https://docs.h2o.ai/h2o/latest-stable/h2o-docs/data-science/if.html)
- isotree 提供多种轴对齐或扩展的隔离模型，另有模型导出、重新加载和针对新样本的预测接口。冻结一份模型后重复打分、逐项核对所用特征和数据范围，是便携模型的合适对照。[isotree API](https://isotree.readthedocs.io/en/latest/)

**待验改善。** 用固定种子在健康训练集拟合，留出较晚且带真值的周期并与逐列 MAD 比较，显示阈值、检出与误报的实际数目。传感器工况切换本身也可能产生短路径；路径证据及异常分不能单独定位损坏部件。用合成数据验证时明确披露，UCI 实测资料仅算需求/数据来源，直到实际完成该数据集的评估。

## P12 · MIDI 标记的 SMPTE 场记表

**需求实证。** Cubase Pro 15 的手册记录了实际交接流程：工程含标记轨时，可把位置标记及循环标记的起点、标记所属轨道一起导出到 MIDI。接收者可以取得音乐工程的标记；将它们交给按视频帧定位的剪辑师，是本项目针对该交接的应用假设。循环标记的起点不包含完整区间，不能据此还原结束点。以下资料查阅于 2026-12-01。[Cubase 导出标记说明](https://www.steinberg.help/r/cubase-pro/15.0/en/cubase_nuendo/topics/markers/markers_exporting_markers_via_midi_c.html)

- Mido 1.3.2 说明各轨时间采用 delta tick、PPQN 默认速度为每四分音符 500000 微秒，并提供给定速度下的 tick2second。它可核对各恒速段的持续时间；跨速度事件要分段累计，再与来自其他轨道的标记对齐。[Mido 文件时间说明](https://mido.readthedocs.io/en/stable/files/midi.html)
- Fourmilab 的 MIDICSV 将 SMF 解为带轨号及绝对 tick 的 Marker_t、Cue_point_t 和 Tempo 等记录，提供独立的二进制解码与来源轨核对。其 CSV 中的 tick 仍需结合速度及视频帧率解释。[MIDICSV 事件格式](https://www.fourmilab.ch/webtools/midicsv/)
- FFmpeg 的 libavutil 将连续帧号转换为跳帧时间码，30 名义帧率使用 17982 帧的十分钟周期，可作为 30000/1001 fps 的独立帧号对照。它只做帧号与时码的映射，不读取 MIDI 速度轨。[FFmpeg timecode.c](https://www.ffmpeg.org/doxygen/trunk/timecode_8c_source.html)

**待验改善。** 场记表应保留来源轨、原始 tick、累计时间、实际帧号及标签。以两个速度事件夹住跨轨标记、多个标记同 tick、缺省速度为样本，核对分段积分和明确公布的帧取整策略。30000/1001 fps 从零起算的第 1800 帧标为 00:01:00;02，第 17982 帧为 00:10:00;00。跳过的是时码标签，视频帧连续。明确输入是 PPQN 分辨率的 SMF Type 1、是否处理 SMPTE Offset 及目标时间码起点；输入文件采用 SMPTE division 时需独立解释。

## P14 · 滑栅动画双版印刷

**需求实证。** 艺术家 Opreston 发布了一个奔跑猫动画卡的可印作品，说明将交错画面印在普通纸上，把条栅印在透明胶片上，滑动胶片即可观看。MIT 团队在 UIST 2025 论文中展示六件实际制作的栅障动画，并具体报告条带方向或间距失配导致串帧的原因。可观察的验收问题是两版能否对准、每次位移是否只显出对应帧的条带。以下资料查阅于 2026-12-01。[艺术家的制作说明](https://opreston.artstation.com/projects/5WEoxW) · [FabObscura 研究与实物](https://hcie.csail.mit.edu/research/fabobscura/fabobscura.html)

- Edgar Guevara 的 MATLAB 实现（2020）从一组帧及透明条宽生成两张图像，一张印在白纸，一张印在透明片。它是双版生成的直接对照，可用来核查输出数量、相位次序和栅宽。[作者实现](https://github.com/guevaracodina/barrier_grid_animation)
- FabObscura 将遮挡图案参数化，可交互预览并制作滑动、旋转与视点变化作品。其原理图给出 N 帧、透明条宽 w 时遮光条宽为 (N−1)w，提供直线滑栅的独立几何基准。[系统与几何约束](https://hcie.csail.mit.edu/research/fabobscura/fabobscura.html)
- Opreston 的成品用一幅文件分出交错画面及透明面罩，与用户实际打印和装配的过程直接对应。可比较导出比例、分版指示与动作可辨度，不能从商品展示推断一款工具的印刷精度。[艺术品与装配示例](https://opreston.artstation.com/projects/5WEoxW)

**待验改善。** 使用不同颜色与编号的输入帧，在每个整数条宽位移下，逐列检验透光处确实来自目标帧，滑过一个周期应回到第一相位。分别记录条宽、单位、印刷尺寸和两版配准标记。到达某相位时仅可见原帧约 1/N 的窄条，数字测试不能当作透明胶片、墨层与实际对位的实测。
