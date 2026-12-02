# fd6c785e3e 候选研究修订

日期 2026-12-01 UTC。P05、P06 替换原候选，P07 仍采用 fd6-c.md 中的 WebVTT 方案。已检查 /workspace/fd6-coord/registry 中可解析的 384 条 P*.json 主题与机制，按关键词和近邻记录核对。后续共享登记按最新远端头重新确认。本记录描述实际查阅和设计，尚未验证软件。

## P05 · Blorb 资源查找预检 / blorb-atlas

**用户行为和需求。** 交互小说作者或归档员提交 .zblorb 时，希望知道游戏对图像、声音和故事程序的资源调用最终打开的是哪段字节。Blorb 规范有按图号 3 查找实际资源的实例。作者维护的 blorbtool 可同时列出物理块、字节位置和资源，Glk 的加载接口也区分资源号与块序号。我们推断把损坏引用指向了哪个块头、块内或填充字节展示出来，有助于打包人员定位错误；尚无节省耗时的实测。[Blorb 规范](https://eblong.com/zarf/blorb/Blorb-Spec.html) · [维护者的 blorbtool 源码](https://eblong.com/zarf/blorb/blorbtool.py) · [Glk 规范](https://github.com/iftechfoundation/ifarchive-if-specs/blob/main/Glk-Spec.md)

**机制、交付与技术条件。** 离线命令读取 FORM/IFRS，通过大端长度和奇数填充独立建立物理块起点表，再将唯一首块 RIdx 的每个 (usage, number) 对应到从文件开始计算的确切块头。不执行故事程序。输出可查询的逻辑资源目录、物理块范围、索引行出处、封面 Fspc → Pict 的二跳查找及错误偏移；维护者可复现单一游戏资源调用。可用 Python struct 与原创二进制样书，无需解释器或第三方素材。

**三个参照与差距。** ① 已查阅 Blorb 2.0.5 §1–3、封面说明，RIdx 的记录是 12 字节，多个资源可以合法指向同一块，封面引用的是图片资源号。② 已查看 blorbtool 的源码头部和块列表输出说明，它能列出真实字节位置；本项目集中在因果链和按逻辑键查询，拟交付清单不编辑故事包。③ 已查阅 Glk 的 giblorb_load_resource 与块序号说明，加载器依据 usage/resnum 定位，资源序号和块位置应各自单独可核对。[规范](https://eblong.com/zarf/blorb/Blorb-Spec.html) · [blorbtool](https://eblong.com/zarf/blorb/blorbtool.py) · [Glk](https://github.com/iftechfoundation/ifarchive-if-specs/blob/main/Glk-Spec.md)

**相近登记。** shapeledger--13021313--p08 交叉比较 SHP 与 SHX 几何记录偏移和 DBF 行。runfold--33f78d6c--p05 和 bwf-slice--33bd978d--p15 处理 RIFF 声音的标记和时间。Blorb 的特色是模拟运行时的资源键查找、合法别名及封面到图片号的二级引用，与上述物理记录一致性及时间轴编辑的核心产出有区别。

**主要难点及不确定性。** 1. 区分块首、块载荷、奇数填充及文件外，兼容共享同一物理起点的不同资源号。2. 逻辑键的冲突、元数据块和复合 FORM/AIFF 的资源语义必须区别；未索引的合法元数据块不会触发丢失资源误报。未知在将新用途、新类型与已经确认的类型不匹配区分；报告保留无法判定状态。

**V0 与验收。** 手工计算一个带奇数长度 ANNO、ZCOD、合法 Rect、两个 Pict 编号共享 Rect 的小包和有效 Fspc。目标是输入游戏所见的资源号，输出与手算一致的绝对字节起点与类型。交付时分别注入索引落入载荷、落入填充、重复同一逻辑键、丢失封面目标、越界声明长度；干净包的合法别名与元数据无误报，损坏包显示原因及位置，并保留原文件。覆盖目录和单键命令、JSON 及失效返回码。

## P06 · GROMACS 静态索引组核对 / bead-partition

**用户行为和需求。** 模拟数据分析者在不同工具间交换静态 .ndx 组，并以某组作样本、另一组作对照。GROMACS 的 make_ndx 支持布尔组操作和按原子数限定输入；gmx select 将选区写成可供分析程序读取的 .ndx。MDAnalysis 的 NDX 导出源码显式将内置零基索引变为文件的一基索引。显式问“两个组重叠哪些编号，哪些编号没被任何组覆盖”是由该工作流推断出的产品需求，没有用户访谈。演示使用惰性材料模型中的人工编号珠子。[make_ndx](https://manual.gromacs.org/2025-rc/onlinehelp/gmx-make_ndx.html) · [gmx select](https://manual.gromacs.org/2023.5/onlinehelp/gmx-select.html) · [MDAnalysis NDX 导出源码](https://docs.mdanalysis.org/stable/_modules/MDAnalysis/selections/gromacs.html)

**机制与技术条件。** 输入为 NDX、一份声明的粒子总数（或 .gro 坐标表的记录数）、用户选择的几个候选分组及集合表达式。输出表达式的静态原子 ID 及标准 NDX、新分组的来源、指定分区的多个归属与漏收见证。集合补集严格限定在 1..N。区分文件中条目行号和集合内唯一成员，生成组可排序去重；未要求互斥时仅作为交集观察。 Python、匿名整数、人工构造的无生物组成珠子及 ASCII 文件即可。

**三个参照与差距。** ① 已查阅 make_ndx 的布尔编辑、输入/输出和原子数文档，提供成熟交互基线。② 已查阅 gmx select 的 -on 输出和动态帧约定，静态文件交换行为为本项目输出参照，首版仅承诺明确选定的静态组。③ 已查阅 MDAnalysis SelectionWriter 实际源码，一基转换与自定义命名是输出互操作参照。额外检查了 GROMACS 文件格式页所定义的 .gro 第二行原子数和逐原子记录规则，不能仅信任最大输入索引作为补集总域。[make_ndx](https://manual.gromacs.org/2025-rc/onlinehelp/gmx-make_ndx.html) · [gmx select](https://manual.gromacs.org/2023.5/onlinehelp/gmx-select.html) · [MDAnalysis](https://docs.mdanalysis.org/stable/_modules/MDAnalysis/selections/gromacs.html) · [GROMACS 文件格式](https://manual.gromacs.org/current/reference-manual/file-formats.html)

**相近登记。** bitmap-census--bcb7c28963--p04 比较不同压缩位图布局的交集成本。roi-overlap--ece7--p08 在像素中心判定几何 ROI 覆盖。本项目要求在具有确定总数的一基拓扑编号中做组成员代数、生成可再次载入的 NDX、给出成员属于哪些输入组和源行，以及未分配的 ID。没有发现相同静态拓扑选择工作流。

**主要难点及不确定性。** 1. 明确补集总域、组名/编号的歧义、合法空组和源中的重复、越界项；不同源组之间的重叠是否有错须由用户的分区约束决定。2. 保留原组与导出集合的顺序语义边界。原始有序索引可被某些程序用作有顺序的配对，不得就地改排。未知在真实工程中组名含空格/标点、巨大稀疏补集的频率；提前说明表达式引用语法并对生成量计数。

**V0 与验收。** 以 N=8、A={1,2,5}、B={2,4,8} 手算并交、补集、分区缺口 3/6/7 与重复归属 2。测试针对命名组、空组、同组内重复及文件行号、0 和 N+1、缺总域、括号优先级、合法组间重叠；同时以带 8 粒子的原创 .gro 验证交叉界限。派生 NDX 重读后与手算相等，源文件字节保持原样。
