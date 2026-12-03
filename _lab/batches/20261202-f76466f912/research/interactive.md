# P09 候选研究 · 20261202-f76466f912

研究人 `/root/p09`，接收 `/root` 的专项任务。2026-12-02 UTC。已读 codex-designer `feat/codex-wish-native` 的 SKILL.md 和设计方法，定向查看实验室索引与登记，未取用既有作品素材。以下为立项前设计与验证计划。

## 1．回环渡口（Loop Harbour）· 策略游戏 · 首选

**谁与为何**　想在短残局里学会读轨道的棋类玩家。棋子从一条纵线出发，沿角外回弧进入一条横线。吃子的入口有时与目标隔了整个棋盘，预览完整路线可以让初次接触者看懂因果。

**主流程**　首屏一手吃子局 → 选子并检查去向 → 比较内外环线路并执行吃子 → 战术练习/本地双人及轻量电脑全局 → 逐步复盘。6×6，普通步毗邻八向；吃子沿直线且至少绕过一个角弧，途中无子，吃掉首先到达的敌方棋子。用有向格口与方向驱动，不允许过交点时任意拐弯；标明采用的单子吃法。命名来自爪哇城市，历史来源有争议，避免把起源传说当定论。

**查重**　`Surakarta/苏拉卡尔塔/爪哇棋/拐弯棋` 未返回。Reedline 的 Fanorona 通过逼近和远离成排吃子，此游戏要求外弧拓扑决定接触的第一个目标。已发现重复的 Fanorona、flexagon、书口画、pantoum、移省项目均已淘汰。

**参照**　Ludii 对棋盘与物料、绕环占点和终局给出可核查描述，也是规则模型参照。[Ludii / Digital Ludeme Project](https://ludii.games/details.php?keyword=Surakarta)　Moddable Games 明列移动、绕环捕获及路障，可借其局面说明覆盖歧义；本作在局面上显示每条实际可走路径。[Moddable Games](https://rules.moddable.games/surakarta/)　Bead Game 的图形化实体教学写有连续敌子一并移除的规则变体；采用前两者的单子规则，让变体选择公开可见。[Bead Game](https://www.bead.game/games/traditional/surakarta)

**最大不确定与验证预算**　四个角弧的拓扑、能否经过已离开的起始格和可绕两环路线。先用手工纸上布局验证空边、单环、双环、弧前遇敌、弧后遇友、外边界角点及回到起点；以循环有向轨道作为第二套独立枚举，对称变换后目标集相同。最小可验证结果为同局面先走阻挡时禁止吃子，移走阻挡后沿正确圆弧吃子，留下可重放记录。兴趣/新意/深度/可行性/低验证成本 5/4/5/5/4。

## 2．五缕香札 · 听觉记忆游戏

**谁与为何**　喜欢声音辨识与视觉收藏的玩家。将同音色样本分组可得到一个只由相等关系决定的符号。明确署明听觉改编，不还原真实香木气味。

**主流程与验证**　逐一试听五段合成音色 → 用组标记录听感 → 揭晓自己与标准划分 → 重听错误的两个位置 → 完成三轮短局，保存纪念印样。用 restricted-growth strings 生成 52 种无重复划分，避免给组换名字改变判定。首要不确定是普通笔电可否分辨音色，V0 先只用明显不同的节奏包络、波形与谱重心，并记录试听与试听揭晓差异，不宣称听觉测评。验证 52 个模式唯一、重标号等价、全同和全异、抽取、暂停、无声设备的可读触觉/视觉节奏替代模式。对比 Genji/源氏香/香札/香图无同核心命中。5/5/4/4/4。

**参照**　日本实经营源氏物语研究网站的五柱与 52 图资料帮助校对逻辑。[Jissen Women’s University](https://www.jissen.ac.jp/branding_genji/en/project/feel.html)　Met 展览图录的五种香木与五次比较说明限定实体参照。[Met 图录](https://resources.metmuseum.org/resources/metpublications/pdf/The_Tale_of_Genji_A_Japanese_Classic_Illuminated.pdf)　Smithsonian 收录把这些纹样旋转、重复使用的实物，启发可收藏的当局图样。[Cooper Hewitt, Smithsonian Design Museum](https://www.si.edu/object/genjiko-motif%3Achndm_1976-103-174)

## 3．转场的那一侧 · 两人戏创作工具

**谁与为何**　短片创作者与电影学生在实拍前比较机位、演员位置和剪辑后的屏幕方向。该任务已有 Storyboarder 和 Shot Designer 的产品描述作为公开工作流证据，本次未采访个人。

**主流程与验证**　编辑两位演员与机位 → 看取景器与俯视图同步 → 复制并挪动下一机位 → 逐镜播放、诊断相邻镜头人物左右和视线方向 → 导出分镜纸。对演员连线取相机坐标叉积、对演员作相机坐标投影；当越轴、接近轴线、演员重合时给出不同说明。越轴可以是有意创作决定，允许保留。最大风险是把构图教学当成绝对合法性；基准用连续、越轴、轴上、演员互换、主动标记转场等五组手工场景，检查导出与实际投影一致。查重发现时间码剪辑和《倒片室》固定素材解谜，没有相同的舞台投影创作环节。4/4/5/4/3。

**参照**　Hollywood Camera Work 将机位图、镜头列表和预览关联，本作缩至一段双人戏。[Shot Designer](https://xcart.hollywoodcamerawork.com/shot-designer.html)　Storyboarder 以分镜试放与纸面导出验证构想，简化成同一场景的几何投影。[Wonder Unit](https://wonderunit.com/storyboarder/)　Storyboard Art 的教程图示轴线与中性插镜，提醒不能把构图选择绝对化。[The Art of Storyboarding](https://storyboardart.org/wp-content/uploads/2013/01/TheArtofStoryboardingAnIntroduction_Ebook_v1.3.pdf)

## 4．石线随流 · 曲线嵌石艺术

**谁与为何**　想画一块能看出嵌石方向的小型镶嵌画的创作者。弯道内外两侧的接缝和错缝主动参与画面组织。

**主流程与验证**　选一张原创起稿 → 拖动一条石带的中线 → 比较相邻行错缝或齐缝 → 手工拆分超长/急弯砖、选色 → 输出带砖片和缝隙的SVG。核心为弧长参数化、偏置条带、按行错位、拆分和多边形缩边；急弯发生翻面的片区留空高亮供修正。最大风险为有限曲率半径下的偏置自交；限制在单一开放条带并显示实际可放石宽度，保存用户改动。用直道、U形、过急弯、短线和导出图重读验证无负面积、交叠、漏拆。近似历史《嵌色账簿》处理网格库存优化，与随线铺排几何无关。4/4/5/3/2。

**参照**　Hausner 的方向引导铺砖论文呈现了选中边缘与小砖方向对图形轮廓的影响，本提案直接编辑带状布局。[SIGGRAPH paper](https://www.dgp.toronto.edu/papers/ahausner_SIGGRAPH2001.pdf)　Art of Andamento 的相邻行错缝图像说明指出布片方向改变视觉阅读。[Art of Andamento](https://artofandamento.com/wp-content/uploads/2024/08/Linear-Patterns_Resource-Pack.pdf)　Getty 收藏图录提供实体嵌石的材料、接缝尺度与纹理参考，最终作品采用原创图形。[Getty](https://www.getty.edu/publications/romanmosaics/)

查证附记：Moddable 规则页逐条写明四角中的两层三分之四圆弧、普通八邻域、捕获可选、首次遇敌占点、双方同意结束后按子数定胜负。可作为独立验证的另一种建模：对每个 `k ∈ {1,2}`，正向四个完整横/竖段分别是第 k 行向右、第 (5−k) 列向下、第 (5−k) 行向左、第 k 列向上；段间各跨一弧。交叉坐标在一个有向环里可以出现两次，保留其段身份，不能仅按已访问坐标截断。
