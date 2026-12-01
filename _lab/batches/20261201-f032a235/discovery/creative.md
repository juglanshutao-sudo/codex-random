# 创作组候选与参照

四个主候选采用不同的状态、算法和输出。根工作树与协调分支历史显示，原调车和织机想法与多个已登记项目接近，已剔除。下列验证是建议实验，原型与共同选题登记均由正式负责人另行执行。来源检索于 2026-12-01。

## P09 耳语席 · After the Toast（逻辑游戏）

固定主持座，主持人也是收件人，默认三拍静止；其他五人可换座。两名宾客分别持有不同色主题，各人的三拍倾身谱是左、右或静。每拍开始，所有人把自己持有而尚未转述的话题沿本拍倾身方向转给邻座，该人该话题标已发；静止者保留未发资格。统一在拍末收件，重复来件不会重置已发标记。每关要求两位对象在给定拍次前分别得到指定话题，并让忌闻者从未听过其禁题。选两座交换、逐拍预测与回放，追问某人何时从谁听到什么。桌上左右以顺/逆时针图符标示。定位是爱机械推理与桌游的人。出题与收件轨迹是输出，输入为座次、起信人与倾身谱。

难点是玩家能从谱面提前推断而非盲试。最大未知是三拍能否构成足够不同的关卡。限时 20 分钟试验，穷举固定主持后 120 种座次，找至少三关，每关 1–8 个有效座次，原座次到最近解至少两次互换；检查禁止同拍传播、双件并发、重复来件和同一题可复现。最后用一名独立试玩者验证首次失败是否能从信件轨迹解释。若根本找不到解，先放宽解数范围或增加一拍，再重新穷举。

借鉴 Seated 将可换座人物与约束放在同一界面；Into the Breach 让玩家落子前看见意图；SpaceChem 教学手册展示同步运行与调试。三者分别提供界面、可预判性和分拍调试参照，席次控制两种题目的同时传播是本题自定规则。[Seated](https://seated.game/about) [Into the Breach](https://subsetgames.com/itb.html) [SpaceChem 教师指南](https://www.zachtronics.com/images/SpaceChem%20-%20A%20Guide%20for%20Educators.pdf)

## P10 潮块 · Block Tide（生成艺术）

图案创作者在偶数边长的环面网格上刻下位图，将十六种 2×2 黑白块用交换目的块的方式编成双射。奇偶步更替偏移网格，以规则推演、逐步逆演回到原印，输出任一时刻的 SVG 版画和可复现的种子/规则/相位。可加首尾对照，点击一个图块显示实际前后状态。与纸墨、偏振艺术的区别是艺术动作本身可逆，种子复现还必须保留版本与相位。

最大不确定性是局部可逆规则是否产生易识别的局部变化。先测 4×4 盘跨缝变换、双相位与非自逆双射，100 步正逆逐位回原；再对三种原创种子和规则输出印版供盲审，发现全白或噪声就改规则。奇数尺寸拒绝或规范化须写清；只在限制人口数的规则下声称粒子数守恒。Toffoli/Margolus 给出块置换和可逆条件；Mishin 的模拟器提供编码与正反控制参照；Cellab 的示例规则便于区分规则动态。原图案与规则预设自行设计。[原理书](https://people.csail.mit.edu/nhm/cam-book.pdf#page=157) [可逆模拟器](https://dmishin.github.io/js-revca/help.html) [Cellab 规则库](https://fourmilab.ch/cellab/manual/rules.html)

## P11 灯位编址 · Universe Patch（舞台创作工具）

灯光助理布场前要生成可带到现场的地址总表。Yale 戏剧学院制作电工手册和 MIT 剧团的灯光设计指南记录交接/灯光文书流程；QLC+ 明确拒绝与已有灯具重叠的地址。证据支持现场工作中存在编址与核对任务，尚未证明用户偏好下述布局。[Yale 制作电工手册](https://dgsdinfo.yale.edu/wp-content/uploads/2024/05/Prod-Elec-handbook.pdf) [MIT 剧团](https://wikis.mit.edu/confluence/display/MTG/Lighting%2BDesigner%2BGuide) [QLC+ Fixture Browser](https://docs.qlcplus.org/v5/fixtures-and-functions/fixture-browser)

输入灯号、安装位置、通道足迹、指定 universe 与锁定起点。将 1–512 的闭区间分配给各灯，呈现碰撞位置和空洞，为未锁定灯给出稳定的可解释首个可用位置，固定项永不移位。先展示移动差异再应用。多灯不合格时保留原表并显示未能安置的原因。输出可打印的地址表和 CSV，允许现场按灯号复核。不连接真实灯具。视觉四方向可考虑地址纸带、舞台吊杆图、稠密网格、装箱名单；优先地址网格与现场按位置读取的文本双视图。

最大未知是碎片化场景里简单首适应是否足够，故不宣称最优；小规模用穷举识别「未找到」和「无解」的差别。测试 512 单通道的精确末位、513 溢界、两个不同 universe 的同号、边缘相邻与一格交叠、锁定冲突、输入失败原子性、CSV 引号换行及回读。参照 QLC+ Universe View 的 512 槽格、ETC Eos 的通道/地址组织、Yale 的交接文书约定，只使用抽象灯具足迹。[QLC+ Universe View](https://docs.qlcplus.org/v5/fixtures-and-functions/universe-view) [ETC Eos Patch](https://www.etcconnect.com/WebDocs/Controls/EosFamilyOnlineHelp/en/Content/06_Patch/Patch_Patch.htm) [Yale 手册](https://dgsdinfo.yale.edu/wp-content/uploads/2024/05/Prod-Elec-handbook.pdf)

## P12 字偶校样 · Typecase Proof（字体创作工具）

字体设计者在 TypeDrawers 讨论怎样选择测试词，使用实际词串对比开关 kerning 的效果；Glyphs 指南说明需在成组字偶及上下文中核对。输入本地 OTF/TTF 与用户词串，以相同字体、方向、书写系统、字号与特性，分别用 kern=0/1 整词整形。输出实际 glyph IDs、clusters、x/y advance 与 offset、墨迹定位对照、两行等基线叠印的可打印校样。记录字体摘要、引擎、字号与测试词。默认用一份可再分发且附许可证的参考字体，或显式要求上传。[设计者讨论](https://typedrawers.com/discussion/4561/how-to-determine-a-perfect-test-proofing-word) [Glyphs Kerning](https://glyphsapp.com/learn/kerning)

HarfBuzz 用例提供 shaping 位置、Glyphs 提供评校方法、Impallari 的 Contextual Kerning Tool 说明为何需真实词中对比。[HarfBuzz hb-shape / hb-view](https://harfbuzz.github.io/utilities.html) [Glyphs](https://glyphsapp.com/learn/kerning/) [Contextual Kerning Tool](https://github.com/impallari/Contextual-Kerning-Tool)

难点是字形簇、连字与上下文定位，且浏览器字体回退、总宽度差可能掩盖单字位移。最大未知是本环境是否有可调用的 HarfBuzz 和与其一致的轮廓绘制手段。20 分钟 spike：取实际许可字体和已核验有非零调整的词，比较两次 shape，导出至少一个确切改变的 glyph pen 与一组无变化对照；从同一 font file 按 glyph ID 生成路径或用 hb-view 验证。若仅支持 Latin LTR，则显式拒绝其他输入或标边界。切勿靠手写 AV 表、人工 letter-spacing 或只有整词宽度充当字偶定位证据。零差异作为正常结果；不擅自修改字体。

## 备选 A 齿阶纸 · Bicycle Gear Steps（实用工具）

车手问到宽齿比飞轮的中间档齿距如何影响选择，已有比较器按牙数和轮周计算。输入两套齿盘、飞轮、轮周与目标速度；计算每档传动比、米/转、恒速所需踏频，标出同一盘内换一档造成的踏频跳变。输出并排 CSV/单张比较表。与现有赛道行车线项目的区别是零赛道模型，仅比较给定机械传动。难点是重复档与跨盘换挡；未知是实车兼容性，限定为传动计算。测试 50/25 与 34/17 相等、改轮周只影响米/转、不影响齿比百分比、零齿拒绝。采用 Sheldon Brown 的单位口径、Sherman 的传动布局、用户讨论的选配问题。[Sheldon Brown](https://sheldonbrown.com/gears/) [Mike Sherman](https://mike-sherman.github.io/shift/) [实际选配讨论](https://www.bikeforums.net/general-cycling-discussion/1143106-cassette-steps-gaps.html)

## 备选 B 先响哪句 · First Pattern（概率对局）

玩家从两个不同的 3 位正反面模式中选先响者；投掷带种子的公平硬币至首次命中。显示最长有效后缀、复盘临界转折，由前缀自动机解线性方程获得精确胜率，生成一张胜率循环图。输入两个模式和种子，输出复盘与理论/频率对照。难点是前后缀重叠；未知是玩家能否从叠图理解非传递性。用独立公式核验三组、互换玩家概率之和为 1、模拟可复现；关卡如需限制回合数，将未终止分开计数。参考 Gardner 的非传递问题、MathWorld 规则、Ben Lynn 对重叠的计算。作为游戏价值假设，无商业需求主张。[Gardner](https://mathwo.github.io/assets/files/penney_game/1974-10-01_Scientific_American.pdf#page=126) [Wolfram](https://mathworld.wolfram.com/PenneysGame.html) [Ben Lynn](https://xenon.stanford.edu/~blynn/pr/penney.html)
