# 十六项作品与复验记录

批次 `20261202-55ca865826` · 规则 4.1 · 独立 create_batch。四项探索研究、四项有原始工作流和可再分发实样的实用软件、一项创作工具、三款推理游戏、四项基础系统。

本批有 16 位项目负责人。三个独立研究评审分别负责问题与文献、方法与实现、复现与反例，各自审查四项研究。另三位产品评审分别审查实用软件、创作与游戏、基础系统，每人覆盖四项。界面评审先看桌面和触屏截图，再操作冻结版本。所有人均在本批内分波工作，并发上限为主智能体与六个子席位。

[打开本机作品目录](index.html) · [选题、需求与参照](discovery/README.md) · [初验与阶段提交](snapshots.json) · [独立评审](reviews/) · [全仓作品索引](https://github.com/juglanshutao-sudo/codex-random/blob/main/_lab/catalog/README.md)

## 从哪里开始

- **想直接玩**，打开《折信侦探台》，先根据三个孔判断两种折史，再拆开有外封记号的证物。纸版也能独立玩。[离线界面](../../../packet-witness--55ca86--p10/index.html) · [打印案卷](../../../packet-witness--55ca86--p10/demo/V3/dossier.pdf)
- **想看一次评审怎样改变结论**，打开《检出线之下》，比较只有一次灵敏检测时，旧区间与秩完成界各自支持哪些陈述。[研究与复现](../../../limit-stair--55ca86--p01/README.md)
- **想读系统实现**，打开《撤回之后》，在有循环和多条支持路径的规则图中撤掉一条依赖，核对增量结果与从头求解的固定点。[命令与示例](../../../delta-folio--55ca86--p16/README.md)

在仓库根目录运行以下命令，再打开所给地址。交互作品使用本地相对路径；CLI、实验和纸质作品的依赖及命令在各项 README 中。实测环境为 Linux x86_64、Python 3.12/3.13、Node.js 和 Chromium，部分项目另需 GDAL、Poppler 或 Ghostscript。桌面使用 Chromium，触屏使用窄视口及触摸模拟。打印物已数字渲染，实体织造、裁折和舞台排练留给实物条件。

```sh
python3 -m http.server 8765 --bind 127.0.0.1
# http://127.0.0.1:8765/_lab/batches/20261202-55ca865826/index.html
```

## 项目与证据

| 槽位与项目 | 类别 · 状态 | 独特机制 | 冻结版实测 | 体验与复验 |
|---|---|---|---|---|
| P01 [检出线之下](../../../limit-stair--55ca86--p01/README.md) | 探索研究 · 已复验 | 对多阈值左删失观测反向构造乘积极限阶梯，与限值替代和已知真值配对比较 | 低限极稀少的反例重新模拟 6,000 轮；2,230 个单低限样本均给出非退化界。 | [成果](../../../limit-stair--55ca86--p01/demo/v2/groundwater/report.json) · [独立结论](reviews/P01/) · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/d3f73ec48c3e4ab94d9bc4e4c6a0130188aff897/limit-stair--55ca86--p01) |
| P02 [谁参与了共识值](../../../consensus-offset--55ca86--p02/README.md) | 探索研究 · 已复验 | 在固定外部考核尺度上，配对比较含自身共识与逐室留一均值/稳健中心，并用解析比例和模拟检验 | 匹配误警门槛后 630 万对均值判定一致；中位数方法在五室和十室场景呈现不同方向的漏警差异。 | [成果](../../../consensus-offset--55ca86--p02/evidence/v3/robust/differences.csv) · [独立结论](reviews/P02/) · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/0e45a1b62a48eaf8bc943ada9202ca82abf40308/consensus-offset--55ca86--p02) |
| P03 [容许限能涵盖多少](../../../wilks-bench--55ca86--p03/README.md) | 探索研究 · 已复验 | 按次序统计量二项尾选择单侧Wilks容许上限，与已知总体真分位和按独立批次校准做配对检验 | 精确卷积核对中等相关条件下的 24 格；事后挑最低件使目标达成率由 95.39% 降至 78.19%。 | [成果](../../../wilks-bench--55ca86--p03/demo/v3/selection-calibration.png) · [独立结论](reviews/P03/) · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/14faafd61a93ba2150bf0ee3743f139ad8f0fb1f/wilks-bench--55ca86--p03) |
| P04 [轮换日历](../../../wedge-calendar--55ca86--p04/README.md) | 探索研究 · 已复验 | 阶梯楔形集群时序矩阵投影、残差信息与秩诊断，比较平衡与集中切换 | 逐一核对 36 个排期与 95 个漏列停采掩码，排期在最差漏列场景只保留 35.28% 的原最坏信息。 | [成果](../../../wedge-calendar--55ca86--p04/demo/stress.png) · [独立结论](reviews/P04/) · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/8958bf95b104d84f6d58f5155a653c4cd8739f95/wedge-calendar--55ca86--p04) |
| P05 [台站接缝](../../../seamseed--55ca86--p05/README.md) | 实用软件 · 已复验 | 从记录头、CRC和采样时基重建各通道时间区间，区分缺口重叠与速率变化 | 重读导出的六个通道日，按 12,201 个真实样本核对覆盖，12 个偏移均能查回记录。 | [成果](../../../seamseed--55ca86--p05/demo/v3/daily.csv) · [独立结论](reviews/P05/) · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/a4f4d7b7491843bec53a8b609e6231e1d3fbe93a/seamseed--55ca86--p05) |
| P06 [测站资格簿](../../../gage-qualifier--55ca86--p06/README.md) | 实用软件 · 已复验 | 对齐两次USGS连续观测快照的UTC瞬间，区分值修订、资格变更和真实缺测，以来源证据重算夏令时当地日覆盖 | 用 USGS 前一天实样确定四小时节律，次日验证 6/6；审批筛选零命中与缺槽可分开报告。 | [成果](../../../gage-qualifier--55ca86--p06/demo/v3/salmon-qualified.csv) · [独立结论](reviews/P06/) · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/045fb192bc4e219934c97d6018d4c886a4eb84e2/gage-qualifier--55ca86--p06) |
| P07 [浅滩双栅](../../../shoal-pair--55ca86--p07/README.md) | 实用软件 · 已复验 | 配对读取BAG高程与不确定度及填充值，按连通片输出缺值与异常证据 | 175,668 个异常节点归入九片区域，新旧全量结果逐字节一致。测试机器上的峰值内存约从 174 降至 59 MiB。 | [成果](../../../shoal-pair--55ca86--p07/demo/v3/fixed-runs/regions.csv) · [独立结论](reviews/P07/) · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/1b2865b0aa66145646aec5e1095154774a710174/shoal-pair--55ca86--p07) |
| P08 [交印凭单](../../../press-witness--55ca86--p08/README.md) | 实用软件 · 已复验 | 依据明确的PDF/X子集查出页框、输出意图、字体嵌入与色版风险，报告未知项 | 实样的两项图像对象与 Poppler 相符；两个新控制色版分别着墨 1,200 与 3,200 像素。 | [成果](../../../press-witness--55ca86--p08/demo/v3/image-pattern/page-0001/proof.png) · [独立结论](reviews/P08/) · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/e6dd28b8ba8b6131a5c2b1e07cd8d1cde20f5068/press-witness--55ca86--p08) |
| P09 [双面家书](../../../foldback-cloth--55ca86--p09/README.md) | 创作工具 · 已复验 | 以两套经纬与换层约束求逐综提花和镜读反面，以交织回算检验织稿 | 两件自创作品保存、重开后，576 个双面图格和主作品的 2,304 个经纬交点均能从织稿核对。 | [成果](../../../foldback-cloth--55ca86--p09/demo/v3/weaving-workbook.pdf) · [独立结论](reviews/P09/) · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/eda311a38a3c7b617acf9e70fa5b4d6601f7546a/foldback-cloth--55ca86--p09) |
| P10 [折信侦探台](../../../packet-witness--55ca86--p10/README.md) | 推理游戏 · 已复验 | 离散翻折跟踪纸片方向和层序，通过可见痕迹搜索等价折史 | 第三案的两份物证把四条锁带路线先缩为两条，再缩为一条。独立程序从六页 PDF 的墨记和窗位读回全部路线。 | [成果](../../../packet-witness--55ca86--p10/demo/V3/dossier.pdf) · [独立结论](reviews/P10/) · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/3c367113f9ece4aee7a1906ef415887fce2ab450/packet-witness--55ca86--p10) |
| P11 [静场换景](../../../silent-change--55ca86--p11/README.md) | 推理游戏 · 已复验 | 用占位、翻面、通行冲突和同时操作限制求可行换场，产出重放与最短步证据 | 穷举 138 个平面选择，区分 20 个准点、81 个迟到和 37 个冲突；两条六拍解均可导出岗位口袋卡。 | [成果](../../../silent-change--55ca86--p11/demo/lights-up-alternate-called.pdf) · [独立结论](reviews/P11/) · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/f6bc61e9ef8a43c38ad450297701f717626522f5/silent-change--55ca86--p11) |
| P12 [正午还没到站](../../../noon-transfer--55ca86--p12/README.md) | 推理游戏 · 已复验 | 把经度偏移、均时差、民用日期与换乘不等式组合成可查验的时间证书 | 校时工作台可追到原始钟面，重算跨日接力票；独立验过 18 种选择组合，修改依赖读数会作废旧票。 | [成果](../../../noon-transfer--55ca86--p12/demo/workbook.pdf) · [独立结论](reviews/P12/) · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/3feee3972e46f5ca406cab64d2f11f36094daa96/noon-transfer--55ca86--p12) |
| P13 [双向帧谱](../../../frame-duet--55ca86--p13/README.md) | 基础系统 · 已复验 | 同一类型化字段序列控制增量解码与编码，对切分等价、长度依赖和不完整帧给出见证 | 8 条真实 SoundFont 预置可逐字节回写；32,768 帧实测逐行输出内存峰值 11,304 KiB，数组模式 169,728 KiB。 | [成果](../../../frame-duet--55ca86--p13/demo/v3/score-trace.jsonl) · [独立结论](reviews/P13/) · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/23cc970379122778bc1ab7fa1e594c5e3832a24e/frame-duet--55ca86--p13) |
| P14 [展开账本](../../../unwind-ledger--55ca86--p14/README.md) | 基础系统 · 已复验 | 正常与异常控制流和线性资源的抽象状态汇合，输出违反恰好释放约束的路径 | 62 种循环排程中有 42 种含多次故障，共重放 258 次读取，资源取得与释放全部配平。 | [成果](../../../unwind-ledger--55ca86--p14/evidence/v3/witness-tour.txt) · [独立结论](reviews/P14/) · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/14d1e2ad5123fe151d4db7d1f216871795b4cc99/unwind-ledger--55ca86--p14) |
| P15 [不确定时钟](../../../contingent-clock--55ca86--p15/README.md) | 基础系统 · 已复验 | 在声明的有限离散时间/情景语义中对不可区分观察前缀求存在决策与全称环境的制胜策略 | 压缩策略图与策略树在 638 条回放中逐刻一致；256 个情景的样例从 107,088 缩至 34,292 字节。 | [成果](../../../contingent-clock--55ca86--p15/evidence/v3/scale.json) · [独立结论](reviews/P15/) · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/aed28b741ae543e539084fbab098b90f62bdf7f5/contingent-clock--55ca86--p15) |
| P16 [撤回之后](../../../delta-folio--55ca86--p16/README.md) | 基础系统 · 已复验 | 用时间戳批次与递归支持维护避免循环自证，输出撤回传播并和全量固定点核对 | 对 512 种三节点有向图的 1,023 个历史版本核对 9,207 次查询；可查到一次撤回怎样改变剩余的证明路径。 | [成果](../../../delta-folio--55ca86--p16/evidence/proofs-v3.jsonl) · [独立结论](reviews/P16/) · [代码](https://github.com/juglanshutao-sudo/codex-random/tree/3704e3186d310b87ad4ded9c47b1e18d8e7af834/delta-folio--55ca86--p16) |

16 项公开入口从同一冻结源码检出再次实际运行，退出码及输出摘要见 [整批复跑](verification/cli.json)。发行元数据与原冻结树的对应、变更前后的摘要见 [发行记录](publication.json)。[桌面目录截图](verification/desktop.png) · [窄屏目录截图](verification/mobile.png)。

## 结论范围

- **P01 检出线之下**　按低限档单独估计需要报告限外生分配。区间可以很宽，拒发与涵盖分别计数。
- **P02 谁参与了共识值**　实测流量计样本没有实验室偏移真值；模拟率随噪声、规模和校准方案改变。
- **P03 容许限能涵盖多少**　达成率限已声明的批内相关、取整和设备偏差模型；独立批数由采样设计决定。
- **P04 轮换日历**　结果限预定停采与指定协方差；原协议的 5% 优势假设未获得支持。
- **P05 台站接缝**　完全未送达的预期通道需声明；可信覆盖依据受支持的记录和校核范围。
- **P06 测站资格簿**　节律、时区或下载范围不同时需分别声明；被手动移除全部分页证据的截断需原始提取记录。
- **P07 浅滩双栅**　极为碎片化的异常区会增加临时磁盘开销；支持的原生格网及元数据范围见项目说明。
- **P08 交印凭单**　只检查声明的交印条件；显式图像蒙版及物理印刷机表现需额外复核。
- **P09 双面家书**　通过模拟触屏和数字提挑表核验；尚未实机试织、测量纱线张力或收缩。
- **P10 折信侦探台**　纸样几何与浏览器实测；纸厚、实际穿锁和耐久性未经实物试验。
- **P11 静场换景**　结论基于屏上离散舞台、固定场图和数字印版；实体布景车与舞台排练未验证。
- **P12 正午还没到站**　1897 年的站点与时刻表属于作品设定；纸钟读数经数字渲染核对，尚未实物装配。
- **P13 双向帧谱**　流式内存仍受单行、单帧和读取块影响；最短兼容性见证依赖给定字母表和预算。
- **P14 展开账本**　保证限已定义的字节码及故障模型；到达搜索预算时会单列未给出见证的结果。
- **P15 不确定时钟**　时间为有界整数，枚举成本可指数增长；最小单情景样例改用图表示多出 37 字节。
- **P16 撤回之后**　每个成立结论返回一条有效证明，长度没有最短保证；缺席核验需要从头计算。

P15 的 CSTNU 大学资料库另有可直接打开的[项目首页](https://profs.scienze.univr.it/~posenato/software/cstnu/index.html)。

## 保存依据

初次登记以第 3.3 节的非强制事务发布，序号 1320—1335。后续状态写入同一批次归属。初次登记和审查修订均可从 Git 历史核实。公开发布范围是本批源码与展示材料。运行证据以各项目目录内的版本记录为准。[登记事务](https://github.com/juglanshutao-sudo/codex-random/commit/3b2a237578e827be9e31b7fb3df0bcaa524da7e4) · [当前共享登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-55ca865826) · [逐项最终提交与结论](release.json)
