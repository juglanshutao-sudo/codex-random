# 需求与参照

查阅日期为 2026-12-03。历史问题描述的是报告时的软件环境，现行版本的行为用本项目保存的实验结果单独描述。

| 参照与实际观察 | 对本工具的具体影响 | 适用界限及差距 |
| --- | --- | --- |
| nbformat 5.11 文档的 Cell attachments 将附件定义为单元格内按文件名索引的 MIME bundle，source 可为字符串或字符串数组。[格式说明](https://nbformat.readthedocs.io/en/latest/format_description.html#cell-attachments) | 单元内查找、保留原始单元位置、拼接数组 source。原始单元有附件也计入未用清单。 | nbformat 具备完整模式校验及跨版本转换；本工具接受版本 4，验证导出依赖的结构。 |
| nbconvert 7.17.2 的 HTML 渲染器按 MIME 选择和产生 data URL。ExtractAttachmentsPreprocessor 则逐项取第一种载荷，按原名写资源并用文本 replace。实际运行双单元样本时，HTML 有两张图，按名资源表只剩一项。[源码](https://github.com/jupyter/nbconvert/blob/7.17.2/nbconvert/preprocessors/extractattachments.py) · [固定回归文件](https://github.com/jupyter/nbconvert/blob/3793bf8574408dc6c38266b8c9a80be015285386/tests/exporters/files/attachment.ipynb) | 以 HTML 的解码字节为独立对照；按 SHA-256 命名，逐次引用保存 MIME 和文件定位。 | nbconvert 有多种模板及 PDF/HTML 终端导出。本工具交付 Markdown 及可核验的图片包。 |
| CommonMark 0.31.2 §6.4 示例 572–583 展示了内联、引用、嵌套说明、大小写折叠、标题等边界。[规范](https://spec.commonmark.org/0.31.2/#images) | 通过 Pandoc 的 CommonMark AST 查找 Image；分别解析各单元定义，合并后写回 Markdown，避免同标签跨单元串图。 | Jupyter 扩展语法与 CommonMark 并非完全一致；HTML 图片的附件 URI 暂登记给人工处理。 |
| 运行 Pandoc 3.1.11.1 的 CommonMark reader 和 JSON writer，实际读出不同的 Image 与 Code 节点。管道表、数学、代码等是独立语法节点。[Pandoc Markdown 扩展](https://pandoc.org/MANUAL.html#extensions) | 加入模板无关的语法树转换与回读检查；不执行 notebook kernel。 | Pandoc 规范化 Markdown，保留的是受支持元素的渲染结构。逐字符保留原版排版仍是后续方向。 |

## 谁遇到了问题

2022-07-03，rursprung 记录了在 JupyterLab 3.3.2 中把剪贴板图片粘入 Markdown 单元，随后使用菜单导出 PDF。LaTeX 日志找不到 `attachment:…png`。问题有操作步骤与失败日志，后来被标为重复问题。这里的证据支持“内嵌附件在导出链路中可能丢失文件对应关系”。课程作者将 Markdown 移交排版人员是本项目据此选择的场景；上游报告人未声称从事教材制作。[nbconvert issue 1803](https://github.com/jupyter/nbconvert/issues/1803)

原有操作是直接使用 Jupyter 的导出流程。我们的改进指标为同一份固定回归文件中的两个嵌入引用，均可由接收者定位到独立文件，解码后的 2,180 与 11,002 字节逐图和上游 HTML 匹配；人工节时与人群规模没有测量。清单直接显示同名键的两个作用域。[基线](v0.json) · [逐图结果](v1-real-manifest.json)

## 来源与许可

export.py、核查程序、测试、合成降温数据及绘图脚本由本项目原创，使用仓库内 MIT 许可。合成温度和示意图不代表实验测量。Python 与 Pandoc 为外部运行依赖；本项目没有分发其程序。真实上游输入通过只写新文件的取样脚本重建，URL、commit、预期哈希均固定。nbconvert 项目使用 BSD-3-Clause。[上游许可](https://github.com/jupyter/nbconvert/blob/3793bf8574408dc6c38266b8c9a80be015285386/LICENSE)

## V3 的 HTML 插图参照

Jupyter Notebook #6191（2021-09-28）报告了用 div、center、img 包含粘贴的附件后，屏幕显示正常、打印预览中图像消失。#1885 的使用者讨论了给粘贴的图保留原始分辨率，并用 HTML 的 width、align 控制版式。V3 按这两种公开写法重建 Markdown 单元，用固定 nbconvert 样本原有的两个同名附件作载荷，核对重新渲染的 HTML 中的 src、alt、width、align 与实际图像字节。此输入重建了报告中的用法，尚未测试原报告人的具体打印机或浏览器。[打印报告 #6191](https://github.com/jupyter/notebook/issues/6191) · [尺寸需求与实例 #1885](https://github.com/jupyter/notebook/issues/1885) · [重建记录](v3-html-real.json)
