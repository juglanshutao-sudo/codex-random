# 独立审查入口 — V2/V3 当前待复审

项目 `20261202-d5305138-P07`，作者 `/root/p07`。当前软件 **1.1.1**，默认求解器 **structured-swaps-3**。V2 两项 Minor 的作者修正与 V3 实现、实测已完成；新的独立复审尚待根负责人绑定不可变源码目标后派发。作者没有自行签署通过或执行 Git。

根负责人传回的旧 V1 ops 独立审查确曾执行，其原始报告/枚举日志在第二次环境丢失时未保存。这里不补造该日志，不把历史结果当作当前独立证明。原 V1 生产证据、作者报告和旧负结果均保留，新审查须针对当前确切冻结版本真实重跑。

## 先读与定位

- `README.md`：使用流程、约束语义、输入/输出和当前限制。
- `docs/owner-report.md`：本轮真实命令、数据、比较公平性、软目标退步和仍unknown的压力输入。
- `docs/format.md`：分量构造条件、CSP支持缓存/回退、必要容量界、预算计量与独立校验边界。
- `docs/v3-design.md`、`v3-validation-protocol.md`、`v3-refinement-protocol.md`：实现/运行前固定的协议。
- 批次 `briefs/P07.md` / `briefs/REVIEW.md`：范围与独立审查要求。

## 建议独立动作

1. `python -m unittest discover -s tests -v`。检查旧V0容量目标与Cramér’s V已知答案，以及真实图/CSP、固定身份、预算和重封反例；不要仅按测试数量判断正确。
2. 独立推导和枚举小图，覆盖断开图、奇数组容量、固定单位、空位、父处理与生物上限同时出现。作者已有180例/17,862枚举，但新的评审应自行设计反例。重点审查trail回退后support是否精确，以及容量上界/强制是否可能误剪可行解。
3. 对满96/384严格双色seed0/1/2复核已知物理见证、zero-soft-swap初始化，并改变孔洞与固定位置，排除棋盘特判。原random对照与V1六个失败仍可查阅。
4. 复核 `evidence/v3-refinement/extra-four-color-stress.json`：三个已知可行四色384仍unknown。节点、工作计量和墙时分开，`domain-scan-v1`与`support-bitsets-v2`工作不可直接比值声称加速。
5. 阅读不导入生产求解器的 `verify.py`，自行重封SHA的布局/初始分数/预算等反例；验证器不能认证搜索计数是否真实执行，这个边界已公开。
6. 在新输出路径实际执行plan→validate→export、比较和带原因选择。整轮脚本可用 `python scripts/reproduce_v3.py --run-label independent`；名称必须未使用，不能覆盖作者或历史证据。
7. 先实际打开 `evidence/v3-refinement/preview-print-original-96.png`、`preview-print-original-96-feasibility.png`、`preview-strict-384-detail.png` 与所有九张联系表，再查看渲染源码。五图册57页、十张SVG均有真实图像。没有浏览器、硬件或真实实验验证。
8. 用 `python scripts/source_manifest.py --check` 核对**当前**schema-2源码范围；添加评审文件不应使其失败。旧schema-1 `evidence/source-manifest.json`保留历史范围，不应在当前源码上重建覆盖。category应精确为C。

## 源码与交付绑定

`evidence/source-manifest-current.json` 绑定生产代码、测试、脚本、原始输入和列明的技术文档。reviews、owner/iterations/visual状态、project.json、生成证据和成品被明确排除，避免审查报告与被审散列互相包含。报告可引用该source-only散列；完整交付和评审目标仍由根负责人的不可变Git快照绑定。

当前作者证据：`evidence/v3-refinement/`；当前成品：`examples/v3-refinement/`。历史primary：`evidence/v3/`、`examples/v3/output-*`；历史V1：`evidence/v1-results.json`、`examples/output-*`、`docs/owner-report-v1.md`。保留所有负结果；新发现回派同一负责人修正后，分别追加新验证，不把旧失败改写成成功。
