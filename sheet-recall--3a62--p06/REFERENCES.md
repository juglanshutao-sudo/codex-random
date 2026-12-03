# 需求、参考及来源

于 2026-12-02 访问以下一手页面。阅读了具体功能文档，未运行 InDesign、pdfcpu 或 pdfimpose，也未复制其实现、文案和页面图像。

| 材料 | 实际观察 | 在本项目中的落实与差距 |
| --- | --- | --- |
| [Adobe Community，2024-04-11，David Wendelken](https://community.adobe.com/questions-671/how-to-print-a-multifile-book-in-multiple-signatures-889214) | 发帖人要用双面 11×17 纸印 448 页、14 个 32 页帖，提到卡纸后的四页补印以及手工分配四页时版心缩水。回复给出串页顺序，并提出先分帖后选择纸张。 | 用 448 页规模核对页号归属，单张复用已排好的两面，工单给出实际尺寸。该帖是一名使用者的具体需求，未给出发生率或节省时间。样例《Mill Creek》为原创虚构稿。 |
| [Adobe InDesign，Print Booklet / Preview booklet printing](https://helpx.adobe.com/indesign/desktop/print/print-booklets/preview-booklet-printing.html) | 预览显示带印刷标记的展开面；汇总显示页范围、帖尺寸及打印配置。Adobe 商业软件及版权文档。 | 借鉴双面检查；将原面号和补印面号写入独立回插工单。此预览页描述印前检查，本项目的入口在出现缺陷后按逻辑页查张。 |
| [pdfcpu，Booklet](https://pdfcpu.io/generate/booklet/) | 2-up 文档给出连续正反面的示例，支持 multifolio 和每帖张数，能够排出多帖印件。[源码许可 Apache-2.0](https://github.com/pdfcpu/pdfcpu/blob/master/LICENSE.txt)。 | 固定生产印件与配方后，局部重印直接抽取面。保留参考的正反成对原则；本项目的图层、纸型和拼版选项较少。 |
| [Louis Paternault，pdfimpose Hardcover](https://pdfimpose.readthedocs.io/en/stable/lib/hardcover/) | 文档从双面印刷、折页、按组叠帖一直说明到装订；API 提供 group、折法及边距。[发布元数据 AGPL-3.0-or-later](https://pypi.org/project/pdfimpose/)。 | 把该实体装订次序用于工单“从外向内数第几张”；实现只支持一次中折，并不实现 Hardcover 的多折和裁切方案。 |

同库的 Gather Proof 关注整册生成与回读，本项目在建立印次后可以拿走原稿，仅保留封存印件和配方进行局部恢复。完整重新排版、人工已知原面号抽取、按逻辑页补印是三种不同的工作流；此处没有竞争工具的耗时基准或行业首创主张。

## 代码与样本

试样文字、示意曲线、工单设计、实现和测试均为本项目原创。运行依赖 PyMuPDF（AGPL／商业双许可）与 ReportLab（BSD）；测试和演示使用 Pillow（MIT-CMU）。依赖未随项目分发。测试中的 448 页规模来自论坛，示例图纸、PDF 原件与数据均在本地创建。

2026-12-03 查阅 [Ghostscript 命令行文档](https://ghostscript.readthedocs.io/en/latest/Use.html#switches-for-pdf-files)。其 `-dPrinted` 选用打印时的批注和图像选项。本机实际调用 Ghostscript 10.05.1 独立渲染原稿、冻结印件与补印件，换版比较也使用该打印模式。程序从系统调用 `gs`，仓库不附带 Ghostscript。
