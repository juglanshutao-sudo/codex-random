# 验证与阶段记录

## V0 · 输出的两种注释能否由馆藏生态中的另一套软件读取

试做一个 20×10 单页对象，将一条纯文本转录和一幅图像作为两个 AnnotationPage 挂在同一个 Canvas。独立模型 iiif-prezi3 3.1.1 读取并重新导出 JSON，断言文本、角色和页标识符。这个试验只检验基本数据模型，随后 V1 再覆盖文件发布和失败路径。[探针](evidence/probe.py) · [原始读回](evidence/V0.txt)

## V1 · 从扫描输入到 HTTP 消费

实现了输入字段校验、稳定 ID 与页序分离、文件解码、双语描述、转录图层、暂存发布和成品重验。样例原始数组顺序为 2r、1r、1v，正常输出为 1r、1v、2r。第二页实际为 700×820 JPEG，前后页为 620×820 PNG。首轮 PNG 验证发现 Pillow 在读取 EXIF 后已失去 verify 的初始读取状态，改为分开执行完整性检查、重开解码和方向检查。

在 Linux、CPython 3.12.14、Pillow 13.0.0 上运行 15 个端到端测试，覆盖重排、重复键、非法路径、成品目标篡改、后续页失败回滚、既有输出保护和空/多语言转录。独立环境为 iiif-prezi3 3.1.1 与其要求的 Pillow 12.0.0，实际在回环 HTTP 服务读取临时端口的 Manifest 和三幅图像并校验目标、动机、图像解码与页序。[完整测试输出](evidence/V1-tests.txt) · [第三方消费者原始输出](evidence/V1-consumer.txt) · [三页 JSON 摘要](evidence/V1-output.json) · [V1 审查版本的 SHA-256](evidence/V1-files.sha256)

V1 待独立作者外的评审分别核对承诺及参照差距。已有的模型与 HTTP 客户端测试尚未覆盖复杂分章册页或实际馆员使用的浏览器阅读器；这些范围不计入本轮验证。公开服务器和真实馆藏的发布授权由部署者提供。

## V2 · 接收端拒收重复语言变体

独立工作流评审在 V1 发现，编译器接受 de-1901-1901，而 JavaScript Intl 会拒绝此值。提交 a0b39f5 在描述和转录共用的语言校验里按大小写无关方式查重；语言、地区与变体按语法角色处理，使合法 de-DE-1901 仍可编译。新增两项 CLI 回归，检查非法语言建包后清理及合法值重验。此次 V3 全量测试覆盖这两项。[独立评审及复现用例](../_lab/batches/20261202-8fd9f3ac07/reviews/P06/workflow_review.md)

## V3 · 把章节导航与装订页序分开

IIIF 的多章节书示例用嵌套 Range 组织逻辑目录。V1 的 Manifest.items 只支持依次翻页。V3 在清单加入可选 toc，章节和叶页混排，可供一个页面出现在多个章节中。Range 只引用永久 Canvas ID。编译器和成品复查拒绝空目录、未知页、重复章键、同节重复页引用和跨清单目标。带目录的新示例可打开东码头、西码头两节；缺省 toc 的旧输入仍得到原有结构。[IIIF Cookbook 章节目录](https://iiif.io/api/cookbook/recipe/0024-book-4-toc/)

24 项 CLI 测试通过。实测包含三级嵌套、同页跨章节、重排、成品引用错误、错误输入修正后重新发布及 V2 的语言用例。独立消费者 iiif-prezi3 3.1.1 分别打开原册与倒序重装的册页。两份的三页物理顺序互反，整个目录树深度全等，从章节到页键再到转录的引用均可解析。CLI 与消费者从不同路径验证输出。[完整测试输出](evidence/V3-tests.txt) · [独立重排记录](evidence/V3-ranges.txt) · [新示例摘要](evidence/V3-output.json)

用 Mirador 4.3.0 和 Chromium 156.0.8078.79 实际操作目录。从 1r 点击 West pier 跳至第 3 页 2r，读取 b-recto.png 并在浏览器截图检出该页独有的插图色块。随后点 East pier 返回 1r，再翻到 1v。此前的 Mirador 3.4.3 在相同无头环境中可以选择 2r 并请求扫描，但画面只有纸色，未通过绘制检查；该版不列入图像展示验证。独立 HTTP 消费测试也再次读取三份实际图像和转录。尚未验证真实馆藏托管、存取策略及 FromThePage 转录导入。[浏览器运行记录](evidence/V3-browser.txt) · [真实截图](evidence/mirador-west.png) · [独立 HTTP 消费](evidence/V3-consumer.txt) · [冻结版本 SHA-256](evidence/V3-files.sha256)
