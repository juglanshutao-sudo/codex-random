# Canvas Folio · 数字册页编目与发布

本批次 20261202-8fd9f3ac07，第 06 槽，负责人 P06。项目目录 canvas-folio--8fd9--p06/。为数字项目馆员提供从扫描资产目录到可供阅读器加载的 IIIF Presentation 3.0 Manifest 的本地工具。

## 需求与参照

莱顿大学图书馆的 CDS Lab 介绍了手稿图像与描述、结构数据如何形成可读取的数字手稿，以及如何将 IIIF Manifest 导入 FromThePage 开展转录。项目面向准备此类交付的馆员，支持明确的册页顺序、双语标签和逐页转录。[莱顿大学馆藏工作流](https://lab.library.universiteitleiden.nl/working-with-data/enriching-resources/enrichment/)

| 已读参照 | 借鉴 | 边界或差距 |
|---|---|---|
| [IIIF Presentation 3.0](https://iiif.io/api/presentation/3.0/) | 有序 Canvas、HTTP 标识符、语言映射、rights、两类 AnnotationPage | 聚焦静态独幅扫描及纯文本转录 |
| [IIIF Cookbook 多页书](https://iiif.io/api/cookbook/recipe/0009-book-1/) | 单页图像尺寸、paged 与 viewingDirection，物理顺序从 items 读取 | 作者要能独立修改顺序，重排后永久 ID 仍稳定 |
| [IIIF Cookbook 转录](https://iiif.io/api/cookbook/recipe/0231-transcript-meta-recipe/) | 在 Canvas.annotations 以 supplementing 挂载转录，实现与对应页面绑定 | 只承诺页级文本；不同消费端展示能力有差异 |
| [iiif-prezi3](https://github.com/iiif-prezi/iiif-prezi3) | 使用独立实现重开产物并遍历页面和转录 | 项目自身验证还要核对页序、实际图像尺寸及重复键 |

## 承诺与判断

输入为 JSON 馆藏清单及本地 PNG/JPEG 图像，作者指定公共基址、语言标签、权利 URI、阅读方向、稳定页键和独立页序。编译时解码图像并核对声明宽高与 MIME，生成 Manifest、等尺寸 Canvas、painting Image、补充转录和可发布资源。输出到新的目录。命令行可离线重新检查输出包并生成摘要。拒绝不安全路径、含糊页序、重复 ID 和无效权利声明；发生错误时不给出看似完整的包。

技术难点是图像字节与声明的一致性，以及无需重发 ID 的重排操作。V0 用独立模型检查页面与 supplementing 是否可被读回。V1 提供新建—核验—本地 HTTP 读取全流程、中文说明及原创样例。V2 依据外部评审报告修正并复验。V3 进一步处理与成熟读者/发布流程的差距。

验收以真实命令进行：输入数组故意不按页序排列；检查输出顺序、画布绑定、图像解码、语言与权利；独立解析器读取相同清单；错误输入应给出可定位的字段并保留已有输出。 Python 3.12 和 Pillow 已实测可用。第三方消费者仅作验证。目录产物交由静态 HTTP 服务发布，公共端点部署与展示许可由馆员负责。
