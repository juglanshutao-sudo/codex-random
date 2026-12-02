# 实际参照、需求证据与差距

阅读日期：2026-12-02。同一项目在环境替换前已读过下列文档及相关源码展示；恢复时重新读取了可达页面，明确区分本轮重新访问和保留的阅读上下文。没有运行三款参照软件，没有硬件、访谈、用户量或市场规模证据。

## 1. SSI PlatePlanner：样本清单到带 QC 的板与运行列表

主项目：[ssi-dk/CD-MRG-PlatePlanner](https://github.com/ssi-dk/CD-MRG-PlatePlanner)。实际阅读 README 的动态 QC、跨板组保留/拆分、分块随机化、清单读取、可视化及 CSV/表格输入工作流；恢复时重新访问成功。[LICENSE.txt](https://github.com/ssi-dk/CD-MRG-PlatePlanner/blob/main/LICENSE.txt) 为 MIT，已查看仓库许可证入口；本项目未复制代码/图像/数据。

深入页：[QC 配置](https://ssi-dk.github.io/CD-MRG-PlatePlanner/qc_configfile/) 和 [Study 文档/内嵌实现](https://ssi-dk.github.io/CD-MRG-PlatePlanner/study/)。环境替换前实际读过 TOML 的周期/start/end/交替 QC 模式、`randomize_order` 的可复现种子与分组保留，以及分布均匀性相关循环。恢复时这些两个站点页面及尝试的 GitHub 源文件地址未能由检索工具重新访问，因此这些具体阅读记录属于保留的原会话事实，不冒充本轮新访问成功。

直接需求证据是官方清单→随机化→QC 板→运行列表的用法。我们的设计判断是：单板实验中的邻接禁忌、逐孔冻结证据和纸面核对值得独立做深。当前只支持显式固定对照，不支持它的动态 LC/MS QC 时间序列，也没有跨板组分配能力。

另有同名的 [Nitro PlatePlanner](https://plateplanner.nitro.bio/)；此前只读过其 96/384、预留孔与 CSV 页面，不能与 SSI Python 包混为同一产品，也不作为第三个主要参照凑数。

## 2. OSAT：比例容量目标与有界优化

官方入口：[OSAT Bioconductor](https://bioconductor.org/packages/release/bioc/html/OSAT.html)，DOI [10.18129/B9.bioc.OSAT](https://doi.org/10.18129/B9.bioc.OSAT)。恢复时实际重新读取：Release 3.24，OSAT 1.62.0，作者 Li Yan，Artistic-2.0；这些是访问时的元数据，不把以后变化的 release URL 当作固定版本。

深入阅读的固定版本资料：

- [Vignette（3.24）](https://bioconductor.org/packages/3.24/bioc/vignettes/OSAT/inst/doc/OSAT.pdf)：第 2 节的清单、容器、种子、优化及 CSV/robotic-loader 工作流；第 3 节容量比例期望、平方偏差、分块初始化和有限次样本交换；明确说明有限交换可能未达到全局最小值。恢复时重新读取这些部分。
- [Reference manual（3.24）](https://bioconductor.org/packages/3.24/bioc/manuals/OSAT/man/OSAT.pdf)：`create.optimized.setup`、容器/排除孔、`get.experiment.setup` 和平台布局接口。恢复时重新读取入口、算法调用和容器说明，完整运行未做。

直接需求证据是文档对不完整、不均衡样本的多批次分配问题及 CSV 转交工作流的说明。本项目采用相同的一般最小二乘思想，将容量换成单板行列可用孔，并另外计算物理邻接；这是对已知方法的工程应用，不是发明新的实验设计理论。

差距：OSAT 可处理多个协变量的组合层、多个批次及平台容器。本工具只处理处理组与声明的重复分组，不复现其 R 包、不复制示例数据、不报告任何超越 OSAT 的性能结果。我们选择不把技术重复当独立观测报告卡方 p 值，保留 Cramér's V 作为描述性几何关联。

## 3. Opentrons：孔位名、访问器与可转交的布局清单

官方文档：[Python API / Labware](https://docs.opentrons.com/python-api/labware/)。实际阅读 custom labware JSON、Well ordering、Accessor methods、按名称/索引/行列访问、越界 KeyError；恢复时重新读取成功。

直接工作流证据：同一板的 `wells()` 按列遍历，`rows()` 按行分组，孔位名比隐含数组顺序更易核查。由此本工具始终导出 `well`、行列名、行优先索引和列优先索引，并可明确选择 CSV 顺序。2×3 测试使用人工已知顺序 A1,B1,A2,B2,A3,B3 验证，防止与图上显示顺序互换。

差距：我们未实现 Opentrons JSON labware 的物理深度/体积，未生成移液协议，未运行机器人模拟器或实机。文档归属 Opentrons；本项目仅链接、概括公开接口，无代码、品牌资产或图片复制，不把文档整体声明为 MIT。

## 需求结论与边界

目标用户是已有样本清单、需要表达固定控制/禁用孔并把布局交给操作者的实验设计者。三个主要参照共同证明这种工作流存在，不证明市场规模。改善假设是降低行列分配失衡、重复集中与转交时的坐标歧义；本项目用合成案例、已知答案、逐孔复算和打印图册验证软件行为，不以此推断真实实验误差下降。

补充的 [Lab Automation 社区讨论](https://labautomation.io/t/making-a-free-tool-to-lay-out-plates-and-make-worklists-picklists/5258) 之前实际读过工具作者与回复中的排板/工作单需求，属于个别公开讨论，不是用户调研，也不作为技术结论的主要来源。

原创部分是本项目的规格、独立校验器、约束/评分实现、候选审计及图册。ReportLab 为唯一运行时外部依赖（PDF），Pillow/Poppler/Inkscape 仅用于实际视觉证据；它们各自的许可证不由本项目的 MIT 覆盖。

## V3 新增实际技术阅读（2026-12-02）

- [UC Berkeley CS188 — Solving CSPs](https://inst.eecs.berkeley.edu/~cs188/textbook/csp/solving.html)、[Filtering](https://inst.eecs.berkeley.edu/~cs188/textbook/csp/filtering.html)、[Ordering](https://inst.eecs.berkeley.edu/~cs188/textbook/csp/ordering.html)：实际阅读回溯、前向删域、弧一致性、MRV/LCV 的语义与额外计算代价。V3 自行实现显式栈、计数域传播与 MRV；值序结合剩余数量压力和局部排除数，不能冒称完整 AC-3 或通用 all-different 求解器。
- [NetworkX 官方 bipartite.basic 源码](https://networkx.org/documentation/stable/_modules/networkx/algorithms/bipartite/basic.html)：实际读 `color` 的连通分量遍历、相邻点异色检查、孤立点处理，以及 `sets` 对断开图的方向歧义说明。V3 依同一基本图论性质，另做分量方向的全局数量可达性和行列上限搜索；没有依赖或复制 NetworkX 源码。
- [Google OR-Tools — CP-SAT Solver](https://developers.google.com/optimization/cp/cp_solver)：实际阅读整数约束模型与 FEASIBLE / INFEASIBLE / UNKNOWN 状态定义。V3 沿用“找到见证 / 完整证明 / 预算未知”的严格区别，但使用自行实现的标准库 CSP，没有安装或调用 CP-SAT，也不宣称达到其传播和规模能力。

以上是已知算法与状态语义的技术参照，不是本项目提出的新理论。技术来源只作链接与简要概括，未复制文档插图、示例程序或许可资产。
