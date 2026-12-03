# Course Crate · SCORM 课程发布前检查

给即将把课件导入 LMS 的作者。传入发布用 ZIP，按课程组织和活动检查启动地址，列出每个共享资源的全部使用方。对缺失的声明文件，报告清单位置、实际应有的路径和受影响的活动。整个检查离线运行，直接读取 ZIP 中的 XML 和成员字节。

## 立即运行

需要 Python 3.10 或以上版本，仅使用标准库。在项目目录运行以下命令。随附的博物馆示例有游客与讲解员两套组织，三项本地活动共用一份署名文件。

```sh
python3 course_crate.py samples/museum.zip
python3 course_crate.py samples/museum-missing.zip --format json > release-check.json
python3 course_crate.py samples/museum.zip --format csv > activity-list.csv
```

第二条命令预期退出 1。打开 JSON，从被阻断活动的 `blocked_by.resource_path` 直接追到 `light → common → credit`，按 `diagnostic_index` 查到 `credit/file[1]` 缺失 `course/credits/作者.txt`。`resources.credit.referrers` 列出使用该文件的三项活动。把该文件按原名放回导出源、重打包并再次运行，就可核对三个活动是否一起恢复。[完整包的活动清单](evidence/museum.txt) · [缺件报告](evidence/missing.json)

| 状态 | 如何解读 |
|---|---|
| ready | 在 ZIP 内找到本地启动文件，且能读完启动资源及依赖所声明的所有本地文件并校验 CRC |
| blocked | 启动或依赖链存在错误。文本显示最短错误路径与缺件；JSON 的 blocked_by 指向完整诊断 |
| container | 清单中的组织项目没有 identifierref，可通过 trail 关联子项 |
| external | 活动指向远程 URL，静态检查仅展示该 URL |
| external_dependency | 本地入口依赖远程声明，需另行检查网络可用性 |

文本输出按清单顺序显示树和各活动的资源闭包。JSON 额外保留每个 href、解析后的 URI、实际查找的包内路径、文件状态和反向引用。CSV 一行对应一个活动，嵌套路径和闭包为 JSON 数组，blocked_by_json 带资源路径和对应诊断，其余诊断写入 stderr。退出 0 表示检查完成且没有错误，1 表示课程包存在错误或超过检查规模，2 表示输入文件打不开、ZIP 无法读取或命令用法有误。仅有外链或警告时可返回 0。

## 发布流程与处理机制

1. 检查根目录大小写精确匹配的 `imsmanifest.xml`。拒绝重复成员、文件和目录同名、非规范 ZIP 成员名、符号链接和 DTD。若清单在子目录内，给出找到的位置。
2. 读取 IMS 内容包命名空间下的组织与嵌套 item，保留组织默认项、项目顺序、可启动父项以及原始标题。检测重复 ID、失效的默认组织、未知资源引用。
3. 沿清单、resources、resource、file 的祖先继承 `xml:base`。按 URI 规范区分目录基址和文件基址，分离查询和片段后解码 UTF-8，再按 ZIP 的实际大小写匹配文件。绕过根目录、无效转义、目录启动地址会触发错误。活动 parameters 合入显示的启动 URI。
4. 从每个活动对应资源做深度优先遍历，保留发现顺序并去重。每个共享节点记录各个组织的使用方，缺件、未知依赖或依赖环会阻断受影响活动。对所有声明资源做文件检查，各路径只读取一次。外部 HTTP(S) 地址仅记录。
5. 以错误声明作起点，对资源反向依赖图做一次多源广度优先遍历。每个 blocked 活动给出一条边数最少的资源路径，同长时按首次入队顺序选取。JSON 的 diagnostic_index 从 0 开始，完整问题集保存在 diagnostics。直接指向未知资源的活动返回空资源路径。

**验收与不确定性。** 同一个博物馆资源从两个组织共三次抵达署名文件，删除该文件应恰好阻断三条路线。上游 Adapt 模板的唯一入口应解析成 `index_lms.html`；Moodle 的缺清单和错层级用例应分别得到准确诊断。用公共样本和独立小探针对照这些结果。作者节省的排障时间尚未测量。主要技术难点是区分查询与实际文件名、传播跨活动依赖错误，并在重复或错误声明时给出可操作的位置。

### 活动参数与启动地址

SCORM 2004 的 `launch` 给出 CAM 示例 3-32 构造的**字面启动地址**。先解析 `xml:base` 和资源 `href`，保留编码字符及显式空查询（例如 `page.html?`）。随后去掉活动参数开头的 `?` 和 `&`。以 `#` 开头的参数只在资源地址没有 `#` 时追加。其他参数整串追加到地址末尾，分隔符由整个地址中是否已经出现 `?` 决定。[IMS Content Packaging §4.2](https://www.imsglobal.org/content/packaging/cpv1p1p4/imscp_infov1p1p4.html) · [SCORM 2004 Testing Requirements，REQ_30.6.3.6.4.2](https://adlnet.gov/assets/uploads/SCORM_2004_4ED_v1_1_TR_20090814.pdf#page=72) · [RFC 3986 §5.2.2](https://www.rfc-editor.org/rfc/rfc3986#section-5.2.2)

| 资源地址 | 活动 parameters | SCORM 2004 的 launch |
|---|---|---|
| `lesson.html?mode=1#red` | `#overview` | `lesson.html?mode=1#red` |
| `lesson.html?` | `#overview` | `lesson.html?#overview` |
| `lesson.html?mode=1` | `?lang=en#scene` | `lesson.html?mode=1&lang=en#scene` |
| `lesson.html?mode=1#red` | `?lang=en#scene` | `lesson.html?mode=1#red&lang=en#scene` |

最后一行的浏览器查询是 `mode=1`，片段是 `red&lang=en#scene`。旧实现把 `lang=en` 插到第一个 `#` 前，并保留 `red` 作为片段。该行为在 SCORM 1.2 中继续作为本工具的兼容规则。程序按清单中的 `schemaversion` 识别 2004、CAM 1.3 和 1.3，缺少版本声明时用资源的 ADL v1p3 `scormType` 判断。其余包走兼容规则。两种规则都适用于本地和外部地址。可在 JSON 中分别核对活动原始 `parameters`、资源原始 `href` 和包内文件路径。[SCORM 1.2 CAM，Item 的 Parameters 项](https://lms.technology/for/scorm/1.2/standards/SCORM_1.2_CAM.pdf#page=126)

修订 r1 在三种输出中通过四例，复查新增的八个混合输入时通过四例。修订 r2 通过全部十二例，另复验六份对照包的退出码和完整报告字节。运行 `python3 -B -m unittest -v` 可复验项目回归用例。[r1 原始记录](evidence/activity-parameters-r1.txt) · [r2 作者复验](evidence/activity-parameters-r2.txt)

## 公开参照与样本

| 参照 | 对设计及验收的约束 |
|---|---|
| Moodle validatepackage 测试与解析器 | 发布入口必须在包根；三个上游测试 ZIP 逐字节收录。Moodle 的 validscorm 仅含 39 字节 XML 声明，能通过其位置检查；在本工具的内容检查阶段会得到 invalid_xml。[测试](https://github.com/moodle/moodle/blob/main/public/mod/scorm/tests/validatepackage_test.php) · [解析器](https://github.com/moodle/moodle/blob/main/public/mod/scorm/datamodels/scormlib.php) |
| Adapt Learning spoor | 上游 SCORM 1.2 模板定义 adapt_scorm → item_1 → res1 → index_lms.html。收录模板原文，将其与本项目的占位 HTML 放入 ZIP，以独立探针和 CLI 双重检查。模板占位符保留原样。[模板](https://github.com/adaptlearning/adapt-contrib-spoor/blob/master/scorm/1.2/imsmanifest.xml) |
| pipwerks SCORM API Wrapper | 其 LMS API 查找、初始化和退出流程说明运行时另有验收责任。本工具只检查声明的发布路径、可读取文件和引用关系。[API Wrapper](https://github.com/pipwerks/scorm-api-wrapper) |

[样本来源、原文哈希与许可](samples/SOURCES.md)。原创建模的 museum 示例和损坏对照由随附脚本确定性生成。

## 复验与阶段记录

```sh
python3 samples/make_demo.py
python3 evidence/v0_probe.py
python3 -B evidence/v2_source_probe.py
python3 -B evidence/v3_probe.py --deep
python3 -B -m unittest -v
python3 course_crate.py samples/adapt-control.zip
python3 course_crate.py samples/moodle-badscorm.zip
```

末条命令预期退出 1。批次 20261201-7c41e938，登记 P07，负责人 `/root/p07`。代码入口为 `course_crate.py`，`test_course_crate.py` 含回归测试，`samples/` 可离线复现，`evidence/` 保存实际运行产物。

| 阶段与类型 | 目标与改动 | 实际验证与结果 | 余项 |
|---|---|---|---|
| V0 实质验证 | 独立小探针用真实 Adapt XML、ZIP 和本地入口，确认组织→资源→成员链可取得精确名称 | Python 3.12.14 上逐字节校验模板 Git blob 并对唯一入口做断言。[运行结果](evidence/v0.txt) | 尚未覆盖嵌套及共享依赖 |
| V1 实质实现 | 增加组织树、多组织引用、依赖闭包、各级基址、ZIP 读取校验和三种输出，形成从课程包到诊断的发布流程 | 真实上游回归 ZIP、Adapt 对照和自建 2004 课程通过 16 项自动化测试。三条本地路线在缺同一文件时均 blocked，外链活动保留。[测试](evidence/v1-tests.txt) · [公开样本实跑](evidence/public-samples.txt) | 待独立审查；目前支持单清单包，不解析嵌套 manifest 或 LMS 内动态资源 |
| V2 审查修正 | P14 复现内部空 URI 路段被折叠，原包中的 `course//index_lms.html` 曾以单斜杠误判可发布。修正包内 URI 检查，保留合法目录尾斜杠 | 在基线 `6662910` 的修正上复跑 P14 的 Adapt 双斜杠对照，结果为 blocked / invalid_path。四份上游素材的 Git blob 和两组入口均经脚本断言。[独立审查](reviews/p14.md) · [源样例与路径对照](evidence/v2-source-checks.txt) | 错误传播仍需人工从单个活动反查多层依赖 |
| V3 诊断深化 | 给每条阻断活动提供到错误声明的最短路径；文本、JSON、CSV 均可定位，支持依赖环、共享资源及未解析引用 | 相同输入五个阻断活动的显式路径覆盖由 0/5 提升至 5/5。1,200 资源、80 活动的深链另逐条核对 80 条含 1,199 条边的见证，公用一条缺件诊断。另枚举四个节点的全部 64 种顺序无环图，逐一检查每个活动的最短路径以及终点诊断。22 项测试通过。[前测](evidence/v3-before.txt) · [后测](evidence/v3-after.txt) · [测试](evidence/v3-tests.txt) · [缺件样例](evidence/blocked-activities.txt) | 每个活动显示一个最近原因，其余错误见完整诊断；未做生产 LMS 实机验收 |

静态结果限于清单实际声明的资源。2004 的先决条件、排序、运行时通信、浏览器执行、HTML 和 JavaScript 内动态引用需在目标 LMS 检查。规模边界为每包 50,000 个成员、清单 4 MiB 和 20,000 个元素、200 层、2,000 个资源、250,000 条活动资源关系、单个成员 256 MiB、文件检查累计 1 GiB。超限写入诊断；退出状态供发布流水线处理。

[独立评审与复验](reviews/README.md)
