# 候选池 P09–P16 与两个可替换方向

2026-12-01 UTC。通过 GitHub 连接器直接查看下列 README、官方指南、示例或源码。这里记录观察和待验证设计，后续由各负责人对交付版本做比较。编号和查重以主智能体最新远端登记为准。所有例题、故事和配方应自行创作。

### P09 潮汐档案庭 · B
玩家阅读证词和码头时刻表，询问证人，提交“谁、哪句话、哪条公开记录排除它”的证据链。生成器先建立可行事件序列再植入恰好一个可证明的矛盾，目标是反复游玩时仍需推理。输入种子及回合行动，输出庭审转录和判决。难点是保证唯一解和在失败判决时给出足以学习、但不提前泄题的反馈。最大未知是故事化的证词能否与求解器语义一致。条件为终端和可穷举的小规模模型；逐案枚举、判错、重开、固定种子复局。与分类或观测账本的差异在于主动选择证据并排除其他解释。

Ink README 的示例演示同一对话的选择和汇合；Inform 的自然语言交互小说使叙述与动作共享世界状态；TextWorld 提供可计算的文本游戏环境。应把这些能力分别对照质询的文稿、可感知的案件状态、动作可复演性。[Ink](https://github.com/inkle/ink) · [Inform](https://github.com/ganelson/inform) · [TextWorld](https://github.com/microsoft/TextWorld)

### P10 地形之声 · A
听者输入种子或高程序列，导出带时间码地标的原创双声道音频旅行及地形数据。用多尺度连续噪声合成路线，坡度映射音色或声像，峰、谷和垭口触发离散声部。连续变化与离散地标结合区别于谱曲/织谱。难点是避免微小起伏触发事件风暴以及音色变化掩盖地标。未知在不同采样密度下地标能否辨认。需 WAV 播放及波形检查；比较平地、对称峰谷、相同与不同种子，核听地标声，验证无削波、左右声道与时间码。

OpenSimplex 说明种子可指定的连续梯度噪声；SuperCollider 分离控制语言与合成单元；SCAMP 演示对音乐时间的显式管理及播放/记谱。追求可解释的地形—听感映射与准确时间标记，无意复刻音频工作站。[OpenSimplex](https://github.com/lmas/opensimplex) · [SuperCollider](https://github.com/supercollider/supercollider) · [SCAMP](https://github.com/MarcTheSpark/scamp)

### P11 夜间接线员 · B
玩家读到城镇的来话，根据线路容量、接续时间和有效期决定先接、暂存或转接哪一通。输入班表、种子、玩家命令，输出事件日记、服务结果及结局。核心是线路占用中的有限信息决策。难点是同刻事件先后和保证决策真正影响故事。最大未知是策略空间是否只有单一贪心解。需确定性时间引擎与剧本；比较两条策略，测试拥塞、延迟、超时和保存恢复；无需真实通信网络。

SimPy 将拥塞点建模为受限资源并支持单步事件，对照时序；OpenTTD 的运营模拟提供有反馈的决策参照；Ink 的分支汇合对照服务对象的后续叙事。[SimPy](https://github.com/simpx/simpy) · [OpenTTD](https://github.com/OpenTTD/OpenTTD) · [Ink](https://github.com/inkle/ink)

### P12 三方文本合并 · G
操作者提供 base/left/right 三份文本，获取自动合并文本、冲突区间和保留三侧内容的可审结果。实际需求来自 Git 文档中的“分别修改同一原文后合并”。核心是把两侧编辑映射到共同原文坐标，区分独立修改、相同修改与真实冲突。难点是零宽插入与相邻删改边界，以及重复行导致的对齐歧义。未知是标记是否完整保留三侧文本。需文本或字节边界契约；用 Git 作独立参照，验证一侧不动、双方相同、同点插入、无末尾换行，重构每侧结果。与规则推导或普通双色 diff 显著不同。

Git 指南明确三文件顺序和冲突标记；merge3 示例具名标出各侧，支持 annotated merge；node-diff3 区分差分、补丁、三方合并。可观察改进为自动合并独立更改并缩短人工排查范围，尚无实测工时。[Git 文档](https://github.com/git/git/blob/HEAD/Documentation/git-merge-file.adoc) · [merge3](https://github.com/breezy-team/merge3) · [node-diff3](https://github.com/bhousel/node-diff3)

### P13 归档分类建议 · E
整理者从已有路径和人工类别拟合稀疏词项分类器，对新路径输出建议、支持词项和拒识理由，允许人工纠正并反馈到下次训练，导出归档计划。全流程只消费清单，不搬动文件。Paperless-ngx 公开记录手工设置类别、自动匹配新文档和自动学习的工作流，证明有归档分类需求；只看路径时是否足以区分类别是本项目假设。难点是未见文件名的拒识、避免把已包含目标类别的目录当成泄漏特征。需本地 CPU、许可清晰的已标注样例；按来源/模板分组留出评估、与多数类比较，报告覆盖率和接受预测精度；核对人工覆盖和重训后变化。

Paperless 指南区分精确匹配与自动匹配；scikit-learn 示例用稀疏 TF-IDF 表示文档；fastText 指南介绍带标签的训练数据和分类预测。项目应达到从已有标签学习、人工审阅和可追溯导出的闭环，路径专用效果需单独测量。[Paperless](https://github.com/paperless-ngx/paperless-ngx/blob/HEAD/docs/advanced_usage.md) · [scikit-learn](https://github.com/scikit-learn/scikit-learn/blob/HEAD/examples/text/plot_document_classification_20newsgroups.py) · [fastText](https://github.com/facebookresearch/fastText/blob/HEAD/docs/supervised-tutorial.md)

### P14 无声放映 · A/D
创作者编辑原创声剧时间谱，为门轴、脚步、雨等程序拟音分配时间位置与空间；编译器解析相对前后约束，输出双声道 WAV、事件时间线和可编辑原稿。此处由剧作者安排事件；P10 则由地形数据驱动。难点为依赖环诊断、叠音时瞬态及响度控制。最大不确定是没有采样库时不同场景的听觉辨识度。条件为 PCM 输出与音频播放；测试依赖顺序、重叠、错误引用、固定种子，核听两个完整场景，验证实际帧数和峰值。公开多轨编辑与算法音乐工作流是创作依据，具体文本编排的收益仍待观察。

Audacity 支持多轨混音；Csound 提供乐器/合成系统；SCAMP 显式控制事件的音乐时间。对照分别是层次可辨、声音差异、时间准确。[Audacity](https://github.com/audacity/audacity) · [Csound](https://github.com/csound/csound) · [SCAMP](https://github.com/MarcTheSpark/scamp)

### P15 组合排名器 · G
使用者声明有序母集与固定大小 k，把组合变成索引，反向从索引直接取得组合，或只导出指定索引区间，形成可复用分片与续跑工作流。数学价值是无需枚举全部前序组合即可确定性随机访问。难点是精确大整数、边界与序次一致。最高风险是同一组合在不同约定的排序中被悄悄映射到错误任务。只需任意精度整数；小规模与 itertools 完整枚举逐项比较，大规模首尾及双向复合验证，检查无重复无遗漏的分片拼接，报告实际资源条件。

CPython itertools 文档给出组合的顺序与内存高效迭代；SymPy 源码显式区分二进制和字典序子集排名；more-itertools 的组合配方展示可重用迭代工具链。预期缩短跳至高索引的工作，需实测。[itertools](https://github.com/python/cpython/blob/HEAD/Doc/library/itertools.rst) · [SymPy](https://github.com/sympy/sympy/blob/HEAD/sympy/combinatorics/subsets.py) · [more-itertools](https://github.com/more-itertools/more-itertools/blob/HEAD/more_itertools/recipes.py)

### P16 回廊信使 · B
玩家先走一段路，回卷时留下会逐帧重演的旧行动，再与过去的自己同时压住开关、穿门、递送信件。输入地图和行动，输出关卡结束、回放与成绩。区别于单人寻路或调车，过去每一步成为下一轮确定性伙伴。难点是同时行动的判定和保证可解关卡的进阶曲线。最大未知是真正需要协作的谜题是否能让人自行学会。需离散网格和终端；用已知行动列解关与反例，检查重置和碰撞；保存/恢复后重放比较，演示至少一次只有旧影参与方可达成的目标。

PuzzleScript 规则文档把局部条件与结果明确关联，适合对照同步状态；TextWorld 将文本命令驱动的环境作为可验证任务；Brogue 的明确目标与反复游玩策略提供进程参照。[PuzzleScript 规则](https://github.com/increpare/PuzzleScript/blob/HEAD/src/Documentation/rules.html) · [TextWorld](https://github.com/microsoft/TextWorld) · [Brogue CE](https://github.com/tmewett/BrogueCE)

### 两个备选

- **留白剧场**（文学与程序语言）。作家将句段、格位与复现词写成约束，生成可固定种子重放的短篇和每处选择的解释。区别于声剧和固定选项叙事，主要输出是一篇满足结构条件的文本。难点为求解长依赖和标出不可满足的最小冲突；未知是约束能否产生有阅读价值的变化。终端、原创语料；检查冲突、确定性和至少两件经阅读的成品。[Ink](https://github.com/inkle/ink) · [Inform](https://github.com/ganelson/inform) · [TextWorld](https://github.com/microsoft/TextWorld)
- **诗集勘误席**（实用编辑工具）。编辑者从 PDF 提取断行文本，围绕断词查看上下文并核准哪些连字符应保留，导出连续文本及位置映射。难点为跨页重复词定位和保留语义连字符，未知为建议能否降低误拼。CPU、双语人工标注原文；检查保留/拼接/跳过，以及从结果复核每次更改。与归档分类的训练标签和文件计划工作流无关。dehyphen 的真实示例区分可省断词短横与 EU-Staaten 的组成短横，OCR-D 明确扫描件到全文的步骤，ftfy 示范可复查的文本变换。[dehyphen](https://github.com/pd3f/dehyphen) · [OCR-D](https://github.com/OCR-D/ocrd-website/blob/HEAD/site/en/workflows.md) · [ftfy](https://github.com/rspeer/python-ftfy)
