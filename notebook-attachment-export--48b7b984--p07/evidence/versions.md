# 版本与可复现实验

## V0 · 同名图与语法节点

先写入 [验收约定](plan.md)，再以 nbformat 5.11.1 校验固定来源样本，并运行 nbconvert 7.17.2 的 HTMLExporter 与附件提取器。命令为 `python checks/upstream.py attachment.ipynb`，其中 python 为装有两项上游依赖的环境。基线原始标准输出详见 [v0.json](v0.json)。两处 image.png 分别渲染 2,180 字节的 PNG 和 11,002 字节的 SVG；按名提取只有一个同名资源。Pandoc 正确区分引用式图片与代码样例。V0 尚未编写可交付导出器。

## V1 · 导出并复核

新增完整离线 CLI、按范围选择的混合类型单元格、MIME 选择、文本/编码 SVG 解码、内容寻址、清单与无覆盖原子发布，新增合成的完整降温讲义及其已导出包。检查命令和实际输出如下。

| 命令（从项目目录） | 结果 |
| --- | --- |
| `python export.py examples/cooling.ipynb lesson-out` | 4 单元、3 次引用、2 个独立图像、1 项未用 |
| `python checks/check_package.py lesson-out examples/cooling.ipynb` | 3 次导出引用与 2 个本地图像通过回读；测试另改动一个图像字节并检测到不匹配 |
| `python checks/test_export.py` | 13 项测试通过，覆盖并发发布、临时目录回滚、转义/代码/外部图、同名异图、跨单元缺图、MIME/编码及源文件保持；[原始测试输出](v1-tests.txt) |
| `python export.py attachment.ipynb upstream-out` 后用 oracle 环境运行 `python checks/upstream.py attachment.ipynb --compare upstream-out` | 两个文件的字节数、MIME 与 SHA-256 逐项等于 nbconvert HTML 路径；[原始输出](v1-real.json) |
| `python checks/check_package.py upstream-out attachment.ipynb` | verified 2 exported references and 2 image files |

剩余差距包括 HTML 原生 img 的自动落盘、逐字符保留手写 Markdown 格式、完整图像解码校验与跨操作系统实测。独立评审时可针对两种图像标记、序列化前后的边界及用户可读诊断构造新证据。

## V2 · 验证每个单元中实际看到的图

独立审查人员交换两个单元中均合法的本地图像。V1 核查器只比较整份包的文件和引用总数，仍会通过。作者先补入跨单元、同单元调换和仅移动单元边界三种对照，三项测试在 V1 上均检出原核查器漏报。[独立评审](../reviews/tool-v1.md) · [修复前输出](v2-before.txt)

核查器现在使用 Pandoc 将导出书稿实际渲染为 HTML。按来稿摘要区分自动写入的单元边界和正文注释，读取每个单元中 img 的顺序，再逐件对照清单。在提供原件时，从声明的原单元、附件键或输出号取回 MIME 载荷，直接比对字节。旧版包仍可用原来的边界格式核查。完整性检查针对导出的图片；导出命令返回 1 的诊断包仍应由排版人员处理其缺图及告警。

- `python checks/test_export.py` 通过 16 项测试。[输出](v2-tests.txt)
- `python -B reviews/tools-probe.py . attachment.ipynb` 使用上游验证环境重跑独立审查脚本。原文件和重复构建维持相同 SHA-256，调换案例返回 1，指向单元 1 并列出预期和实际路径。[作者复跑输出](v2-review-replay.txt)

该阶段仍把 HTML 附件图片列为告警。V3 继续处理该交付缺口。

## V3 · 导出作者指定尺寸的 HTML 图

在受支持的 Markdown 单元中，通过 Pandoc 的原始 HTML 节点范围和 HTMLParser 的真实开始标签定位 img，再按属性位置修改 src。保留布局与替代文本，进入与 Markdown 图相同的单元作用域、MIME 校验和去重流程。合成讲义的复习图使用显式宽度 340。HTML 中的缺附件或损坏数据列入 references；含附件的 srcset、歧义的多个 src 保留原文并提示人工处理。raw 单元及围栏中的标签仍作为文本展示。

- `python checks/test_export.py` 通过 20 项测试，覆盖混合 HTML/Markdown 图序、跨单元缺图、错误载荷、注释与代码伪引用、重复 src、标签中的引号及多行属性。[输出](v3-tests.txt)
- `python checks/check_package.py demo/lesson examples/cooling.ipynb` 核对四个单元中的三次引用、两个本地图像。
- `python -B checks/html_upstream.py attachment.ipynb` 按两份公开问题报告的版式重建 HTML 单元，复用上游样本的原始载荷。HTML 重开所得 PNG 2,180 字节、SVG 11,002 字节，均与原件逐字节等同，第二幅的 width=500、align=right 和两幅的 alt 均保留。[重建记录](v3-html-real.json)
- 原件使用未改动的 Markdown 语法，按 README 的 `--compare` 命令重新与 nbconvert HTML 对照通过。[原件记录](v3-real.json)

剩余范围包括 CSS 与动态媒体、srcset 候选解析、跨平台发布验证及图像完整解码。独立终验以评审者后续记录为准。
