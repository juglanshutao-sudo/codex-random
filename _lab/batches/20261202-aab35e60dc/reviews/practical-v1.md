# 20261202-aab35e60dc · 五项 C 类 V1 独立评审

评审人 `/root/r_practical`，普通项目评审，独立于五项作者和 Dot。P05–P08 固定提交 `090c2fa7ef7d693ad9b0f821d3adb19221df508d`，P15 固定项目树 `5ec026b5be3e55265ecb959ea7504ec592030f16`。以下结论针对 V1。已有的公开样例、评审新建输入和仍需实地核对的环节分别注明。

## P05 · BIM 两轮协调议程

**已经交付。** 协调员从两个本地 BCF 3.0 ZIP 生成可带到会上的中文 Markdown、可逐行核查的 JSON。对照 `reader.py`、`diff.py`、`report.py` 与 `__main__.py`，话题、评论、视点分别按 GUID 对齐，路径与附件哈希可追溯，同名话题不会自动合并。负责人筛选查两轮，议题缺席保留为“仅见一轮”。只比指定字段和附件字节，可用范围明确。

**需求与三项参照。** BIMcollab 的离线导入、编辑、保存工作流证明多人可交接 BCF，其 Reports 支持部分议题和历史导出。IfcOpenShell 提供 BCF XML/API 开发能力。FME 2023.1 明确可读写 BCF 2.0、拆出议题/视点/截图。本项目接两份现成 3.0 输出会前变化，尚无协调员在真实连续两轮会议的试用记录。[离线流程](https://helpcenter.bimcollab.com/en/articles/342153-offline-workflow-bcf-manager) · [BIMcollab Reports](https://helpcenter.bimcollab.com/en/articles/351148-use-reports-to-create-a-backup-of-your-issues) · [IfcOpenShell](https://docs.ifcopenshell.org/bcf.html) · [FME](https://docs.safe.com/fme/2023.1/html/FME-Form-Documentation/FME-ReadersWriters/bcf/bcf.htm)

**实测与问题。** 已核 Ubuntu 14 个测试和 buildingSMART 原仓 Document Reference External 附件，确实匹配主题、评论、视点及截图。另写两个 ZIP，以同一 GUID、相同路径分别改状态与截图内容，经真实 CLI 仅得 `topic_field/status` 和 `file_content_changed/snapshot`。把新版唯一 `markup.bcf` 错放包根后，CLI 却以 0 退出，报新包 0 题、旧题仅见旧包、0 项提醒。原因是 `topics()` 用 `endswith("/markup.bcf")` 发现记录，漏掉根成员。会前交接错包时，这会让损坏的导出看似有效。[官方样例与14项检查](https://github.com/juglanshutao-sudo/codex-random/actions/runs/47096095896/job/144217339532) · [独立正反例运行](https://github.com/juglanshutao-sudo/codex-random/actions/runs/47098916260/job/144227186494)

**V2 / V3 复验。** V2 发现根上误放的 `markup.bcf` 时，指明包名、条目和应放的一层议题目录，退出 2 并保留旧报告。真正没有议题的空导出仍可比较。V3 用两次独立工具导出同一议题的脱敏包，验证目录变更、改派、附件同名换内容、范围收缩各自的定位，再让协调员从 Markdown 回到两个 ZIP 中的原件。优先修订输入辨识，保留现有议程和 JSON 证据列。

## P06 · SFZ 乐器交付包

**已经交付。** 从已有 SFZ 入口做 scan、pack、check。源码 `sfzdeps.py` 追踪上下文相关 include 与 default_path、行号和实际路径，`sfzarchive.py` 处理引用闭包、文件哈希与临时目录复查。示例是真实格式的自制 WAV，检测覆盖闲置文件、带空格素材、两层 include、改目录重开。八项 Ubuntu 集成测试通过。[归档检查](https://github.com/juglanshutao-sudo/codex-random/actions/runs/47096095896/job/144217339532)

**需求与三项参照。** sfizz 维护者社区记录了同一组样本和不同映射前缀的用户场景。ToolQuill 核查映射，Polyphone 从编辑器导出乐器，sfizz 本身可加载并合成。Portpack 面向既有乐器文本交接，验收重点在换盘后的路径与文件内容。sfizz 项目自己的 default_path 测试亦展示了无分隔符前缀与新 control 重置，超出 V1 声明的方言。只要离开所承诺的静态子集，源码遍历成功不足以推定播放一致。[工作流](https://github.com/sfztools/sfizz/discussions/1231) · [ToolQuill](https://toolquill.net/music-production/sfz-sample-keymap-auditor) · [Polyphone](https://www.polyphone.io/en/documentation/manual/menu) · [sfizz 固定用例](https://github.com/sfztools/sfizz/blob/f5c6e29f23b8057867c08e88f5f6ac6738baa30b/tests/TestFiles/default_path.sfz)

**独立反例。** 在 Ubuntu 生成编码不同的两个小 WAV，文件名分别有预组字符 é 和 e 加组合重音。两个音高分别引用它们。只有第一个文件时 scan 准确定位 `split.sfz:2`，补第二个后 pack/check 返回 `Verified Duo.sfz with 4 referenced files`。清单中两份 WAV 的 SHA 不同，但 NFC 规范化后只有一个文件名。此检查实际运行于 Linux，未在 macOS 实机解包。在规范等价名称视作相同的目的卷上，两份素材无法保持原有区分。[独立 CLI 日志](https://github.com/juglanshutao-sudo/codex-random/actions/runs/47098916260/job/144227186494)

**V2 / V3 复验。** V2 在构建和复查成员两端以规范化后的组件检查碰撞，保留原始拼写，在冲突错误里同时列两路径和源引用。单个带重音文件应可打包，两种视觉相同拼写指向不同录音时应拒绝。V3 用 sfizz 固定 MeatBassPizz 第三方音色的入口及四个原始 WAV 对照清单，在规范化敏感/不敏感的两种文件系统上重开，必要时以 sfizz render 验证四个样本可达。补充探针按上游 Git SHA 校验每个下载文件，不分发音源。[第三方项目输入](https://github.com/sfztools/sfizz/tree/f5c6e29f23b8057867c08e88f5f6ac6738baa30b/tests/TestFiles/SpecificBugs/MeatBassPizz)

## P07 · 补纸槽的浆量单

**已经交付。** 工作框、两独立尺段、试片干重/体积、原浆浓度与整槽留着率进入 `core.cjs`。检查与签发区分，超差面积、输入路径、输出重名等均有恢复路径。ASCII PBM 与可打印用量单、CSV、JSON 和输入摘要构成可离线复核的交付。Ubuntu 已用实际 Node CLI 复算双叶 8+12 mL、Futernick 1.632 g / 163.2 mL；另用原始 core 独立回放得到比体积 1.5625 cm³/g，文献输入缺损面积150 cm²。没有修复原件或实际补纸槽投料试验。[原始 CLI](https://github.com/juglanshutao-sudo/codex-random/actions/runs/47096889565/job/144220129921)

**需求与三项参照。** Folger 实务明确给出网格计数、相机量面积及一槽多页；Futernick §4.3 提供压干试片标定；AIC 工艺目录提供面积独立复量的参照。工具把这些方法串成逐叶签单；发表例题的复算不覆盖真实料批、透视误差、匀浆或色差。[Folger](https://cool.culturalheritage.org/coolaic/sg/bpg/annual/v05/bp05-08.html) · [Futernick](https://cool.culturalheritage.org/jaic/articles/jaic22-02-004.html) · [AIC](https://cool.culturalheritage.org/coolaic/sg/bpg/pcc/26_filling-losses.pdf#page=14)

**独立反例。** 使用 2×2 像素、4×6 cm 工作框、3 个黑像素、成形比体积 2 cm³/g、目标厚 0.2 mm、留着率 80%、浓度 0.008 g/mL。单叶预计 18 cm²、28.125 mL，与实际核心一致。新增一片同样的叶并填写“不重叠”，得到 status=issued、缺损共 36 cm²、约 56.25 mL；整个工作框仅 24 cm²。单叶计量正确，签发漏掉可由已知数值直接识别的物理矛盾。Ubuntu 首次独立复跑到本项，审核脚本把浮点数与 56.25 严格比较而中止；V8 实得 56.24999999999999。已将审核脚本改为绝对容差 1e-10。[首轮独立日志](https://github.com/juglanshutao-sudo/codex-random/actions/runs/47098916260/job/144227186494)

**V2 / V3 复验。** V2 按同槽所用坐标系比较框内像素总数，提示操作员检查重复录入或摆位；草稿显示 36/24 cm²，签发失败且不给出已签文件。单叶及合法不重叠双叶正常签出，保留超量和不足的实际面积。V3 在采用共同配准时指出重叠像素和哪两叶相交；未共用基准的工单先记录摆位转换，将教学纸的网格面积、实称干投料与签单留档。

## P08 · 骨料仓的逐盘水量回算

**已经交付。** `lib/batchwater.cjs` 同时按生效、发布、取样和失效时刻选记录，以 BigInt 有理数计算烘干固体、湿料及有效水。JSON 给精确分数，CSV 保留 ID、时间和 HOLD，CLI 退出 0/2/3 可区分正常、输入错误和暂停。已核 Ubuntu 的 7 组测试、班次 CSV 与 ACI 英制公开算例：湿砂/湿石/另加水 1378/1957/236 lb 与 ACI 汇总表相符。另读同书 SI 算例，用独立构造的 779/1150/190 kg 输入跑核心，另加水 140.2 kg，两个残差均为精确零。[真实 CLI](https://github.com/juglanshutao-sudo/codex-random/actions/runs/47096889565/job/144220129921) · [ACI 原表](https://www.concrete.org/Portals/0/Files/PDF/E1-16v3.pdf#page=16)

**需求与参照。** ACI 明确基准与配方算例，WSDOT 给出去皮及烘干测量口径，NPCA 说明料堆/天气/采样代表性影响检测值，Iowa DOT 展示按车记录计量的工作流。V1 使用历史记录回算，不含工地传感器或生产批票的对接证据。[WSDOT](https://www.wsdot.wa.gov/publications/manuals/fulltext/M46-01/t255.pdf#page=6) · [NPCA](https://precast.org/blog/aggregate-moisture-content-testing/) · [Iowa DOT](https://ia.iowadot.gov/erl/archiveoct2023/IM/content/527.htm)

**独立反例。** 单仓数据在 01:00 生效、02:00 截止、03:00 才公布，下一条在 04:00 有效。0 时盘的 `UNCOVERED.next_available_at` 给 03:00；实跑该时点的盘却 `EXPIRED`，直到 04:00 才 `MATCH`。以 SSD 103 kg、吸水 3%、含水 5%、倍率1.5和配方水14 kg，04时湿料 315/2 kg、另加水18 kg、两个残差为零。因此算量和暂停正确，下一次“可用”提示容易误导恢复安排；现行 README 只为这个字段定义生效及发布条件。

**V2 / V3 复验。** V2 将“下一份检测发布/生效”和“下一次可计量”区分，可分别记录 03:00、04:00，无法找到时给 null。应复核样龄已过、恰好截止、生效前已发布、同刻冲突四种情况。V3 用有取样/公布/投料原始时间的脱敏班表对照真实票据，保留逐仓原始字段、原单位和两个守恒残差；不以结果接管生产秤。

## P15 · 图书发行地域声明核对

**截图盲读。** 先直接查看实际 Chromium 的 1280×880 和 390×844 PNG，后读 `report.html` 的界面实现。首屏可以辨认编辑按国家审发行声明，CA 筛出 1/2 行，CA-OVERLAP 标“声明冲突”，展开可找到来源文件、Product[1] 以及 WORLD 的 01 和 CA 的 02。手机将两个选择器放同一行、搜索另起一行，证据完整，路径和值分行。正文只给英文冲突原因和代码，须另查 01/02 才知道两条分别声称排他与非排他。桌面截图 SHA-256 `a095965cb4a4c6aa9db781aebff501fa7e4bedd6e768853075a57c36f598955a`，手机 `921f41d0224afbbe65b0f2a2907b753144282d1ce8b45ad671696ccb41777c0b`。[浏览器截屏与交互日志](https://github.com/juglanshutao-sudo/codex-random/actions/runs/47098605248/job/144226109811)

**需求与参照。** BookNet Canada 明确说明同一产品同一国家的地域声明须互斥。Google Play、Kobo 与 Cantook 的接收说明分别给出 WORLD/国家、ROW 及渠道接收子集。实际核对 Kobo 教材原片段，与仓内第04例一致，US/CA/BR 为 01，ROW 为03。不能由出版商声明推定实际在售或合同许可。[BookNet](https://booknetcanada.ca/blog/2015/08/17/onix-21-to-30-sales-rights/) · [Google Play](https://support.google.com/books/partner/answer/6374180?hl=en-GB) · [Kobo](https://kobocontentoperations.zendesk.com/hc/en-us/articles/23350305230875-Sales-Rights) · [Cantook](https://confluence.demarque.com/confluence/cantook-edition/en/gerer-votre-catalogue/ajouter-des-publications/ajouter-des-publications-par-importation/importer-des-metadonnees-en-format-onix-3-0)

**交付与独立反例。** `rights.py` 生成 audit.json、markets.csv 和离线 review.html，`model.py` 保留来源文件、产品和声明序号。Ubuntu 检查读到 16 项通过，七样例×四市场 28 行；浏览器实测国家筛选、展开、搜索空结果、清除和 390px 无横向溢出。评审另构造 NZ 的非排他行，缺 RecordReference，带 `missing RecordReference` issue。用原始 HTML 脚本在 V8 的最小 DOM 实际筛选和展开，标题为“（缺 RecordReference）／非排他授权”，展开后出现异常，但 attention 样式为空，按 review 筛选显示0行。源码在算完权类后仅附加缺标识 issue，按权类筛选会漏掉这项需编辑修复的记录。新写的真实 XML 正/反例另已交给 Python CI 重跑。

**V2 / V3 复验。** V2 将资料缺失与销售权类别分开表达，令缺标识的行可筛入“需处理”，保留可追溯的文件名与 Product[n]。每条证据同时写“01 排他授权／02 非排他授权”，保留原码和路径。V3 混合空标识、跨文件同号、WORLD/CA 冲突与 ROW 例验证三份导出逐行一致；在390px宽和键盘操作下，从“需处理”能定位到具体记录。扩展样本可用 Google Play 帮助页的完整公开 ONIX XML，保留原声明与运行摘要，合同与上架状态不在核对范围。

## 独立探针和证据状态

更正后的 Linux Python/Node 黑箱脚本为 Git blob `9c8eb0629683368963e96cb09f5813abf9d19fae`；第三方 sfizz 与 Google Play 完整样例探针为 `ee3f9b30f2f7960706099e0d1d3ba6cc69362583`。在包含五项项目的 checkout 根执行 `python3 <探针> .`。首稿的浮点断言已更正；本评审记录只将实际读取到的日志和实际运行的核心/UI 结果列为实测，补充 CI 可单独附在这份冻结记录后。
