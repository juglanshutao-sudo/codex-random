# 20261202-18dc73 批次记录

共同登记在 [f316340](https://github.com/juglanshutao-sudo/codex-random/commit/f316340088ed233ea8e8b3cafa95b3ad364cae1e) 生效，P01—P16 的序号依次为 914—929。初次读取的默认分支为 36bfbe02，说明书 blob 为 b0985ad6。初始协调基线 24c74b0 有 352 个槽位；一次推送因非快进被拒。重新检查登记后放弃了与已有折线降采样、秩摘要、保龄计分、Gray–Scott、手势模板和 DXF 弧段核算相近的候选。成功事务的基线为 cab2cc3。

执行环境为 Linux x86_64，Python 3.12.14、Node、GCC、Chromium、FFmpeg、Blender 和 OpenSCAD 在 PATH 中。没有云端硬件实物。初始主分支采用独立稀疏检出，开发前暂存区与工作树干净。共享登记使用另一工作树及普通快进推送。宿主并发上限含主代理共七个，负责人和评审按波次执行。

初始63件旧作的逐项目目录树与 README 版本见 [历史核对](history-36bfbe0.json)。候选细目见 [候选池](candidates.json)。同批 P01—P04 的可反驳假设及基线见各项目的立项文件。

|槽位|作品与用途|类别|研发状态|运行、演示与审查|
|---|---|---|---|---|
|P01|守恒缺读账本 · Countergap Ledger · 历史日相位估计，整数守恒分配，逐时可行上下界与均分对照|F|独立复验中|[运行](../../../countergap-ledger--18dc73--p01/README.md) · [演示](../../../countergap-ledger--18dc73--p01/evidence/example.csv) · [审查](../../../countergap-ledger--18dc73--p01/docs/review-sources.md)|
|P02|分片截止证明 · 多分片页上界与第K项严格界比较，稳定同分排名的停止证据|F|独立复验中|[运行](../../../shard-cutoff--18dc73--p02/README.md) · [演示](../../../shard-cutoff--18dc73--p02/evidence/demo.json)|
|P03|组提交等待窗 · 模拟带容量阈值及最老请求截止时间的单设备组提交与逐条和机会合批基线|F|独立复验中|[运行](../../../commit-window--18dc73--p03/README.md) · [演示](../../../commit-window--18dc73--p03/results/endpoints.csv) · [审查](../../../commit-window--18dc73--p03/docs/review-repro.md)|
|P04|Aisle Ledger · 巷道拣选巡回 · BFS距离闭包和最近邻、2-opt与Held-Karp精确解的配对评估|F|独立复验中|[运行](../../../aisle-ledger--18dc73--p04/README.md) · [演示](../../../aisle-ledger--18dc73--p04/evidence/detours.json) · [审查](../../../aisle-ledger--18dc73--p04/docs/review-method.md)|
|P05|路口转向证词 · 将有方向的相邻路段编为边，以 via-node、from 和 to 的组合求 no/only 约束，记录支持或排除该转移的 relation ID。|C|独立复验中|[运行](../../../turn-relation-book--18dc73--p05/README.md) · [演示](../../../turn-relation-book--18dc73--p05/evidence/v3-relation-7784241.txt)|
|P06|垒间事件簿 · 用逐球事件子集和显式跑者推进同时更新垒位及出局，并将得分关联到原 play 行。|C|独立复验中|[运行](../../../basepath-record--18dc73--p06/README.md) · [演示](../../../basepath-record--18dc73--p06/evidence/scoring-trails.csv) · [审查](../../../basepath-record--18dc73--p06/docs/review.md)|
|P07|掩模交件单 · 从每个 RGB 三元组还原整数 segment ID，按 ID 汇总像素数和外接框，再与逐图 segments_info、类别和 void 口径联查。|C|独立复验中|[运行](../../../segment-delivery--18dc73--p07/README.md) · [演示](../../../segment-delivery--18dc73--p07/evidence/broken-images.csv) · [审查](../../../segment-delivery--18dc73--p07/docs/review.md)|
|P08|日值旗标簿 · 按定宽日槽提取 VALUE、MFLAG、QFLAG、SFLAG，在日历域检查缺失和闰日，按气象要素定义单位及月统计。|C|独立复验中|[运行](../../../climate-flagbook--18dc73--p08/README.md) · [演示](../../../climate-flagbook--18dc73--p08/evidence/presumed-zero-study.json) · [审查](../../../climate-flagbook--18dc73--p08/docs/review.md)|
|P09|最后一圈 · 八向夹击翻子，双方无合法步时终局，残局精确搜索评价错失的终局分差，分章以行动力与腾挪为主题。|B|独立审查或修正中|[运行](../../../last-rim--18dc73--p09/README.md) · [演示](../../../last-rim--18dc73--p09/index.html)|
|P10|梳齿纸雕剧场 / Sliceform Theatre · 以两组正交剖面切分实体，在截片交线上求共同高度区间并生成相向半槽，按指定滑入方向逐件复放。|A|独立审查或修正中|[运行](../../../sliceform-theatre--18dc73--p10/README.md) · [演示](../../../sliceform-theatre--18dc73--p10/evidence/three-portraits.png)|
|P11|台词抽页室 · Rehearsal Sides · 按 Fountain 的场景、强制角色、括注与双声部边界建立发言块，围绕角色台词提取前一提示和同说块并保留源行。|D|独立审查或修正中|[运行](../../../rehearsal-sides--18dc73--p11/README.md) · [演示](../../../rehearsal-sides--18dc73--p11/demo/sides.pdf)|
|P12|显微图层映射簿 · 把 DimensionOrder 编成混合进位坐标，再用 TiffData 的 FirstZ/T/C、IFD 和 PlaneCount 对照物理页数。|C|独立审查或修正中|[运行](../../../plane-docket--18dc73--p12/README.md) · [演示](../../../plane-docket--18dc73--p12/evidence/official.csv)|
|P13|遗漏的分支 · 基于构造子专门化和默认矩阵递归计算模式有用性，生成缺失值见证并由独立首匹配解释器复验。|G|独立审查或修正中|[运行](../../../uncovered-case--18dc73--p13/README.md) · [演示](../../../uncovered-case--18dc73--p13/evidence/demo.txt)|
|P14|听音还原旋钮 · 用已知单振荡器、包络和低通随机合成有标签音色，从分窗能量和相对谐波比训练多输出岭回归，估计起音、释放及截止参数，在独立校准集用重构残差和参数不可辨识区域确定弃权。|E|独立审查或修正中|[运行](../../../patch-by-ear--18dc73--p14/README.md) · [演示](../../../patch-by-ear--18dc73--p14/demo/listen-A-then-B.wav)|
|P15|透光浮雕制版 · 夜鹭 · 把单调的厚度与透光率测量反演为像素厚度，按网格生成顶底面和封边三角形，并正向回读预测亮度。|D|独立审查或修正中|[运行](../../../litho-lamp--18dc73--p15/README.md) · [演示](../../../litho-lamp--18dc73--p15/demo/proof.jpg)|
|P16|四态占时簿 · 在半开时间窗内折叠同刻变更，延续窗前最近一次状态，按 timescale 计量四态驻留并关联层级别名。|C|独立审查或修正中|[运行](../../../trace-residency--18dc73--p16/README.md) · [演示](../../../trace-residency--18dc73--p16/evidence/turnaround-spans.csv)|
