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
