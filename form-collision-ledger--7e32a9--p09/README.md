# Form Collision Ledger

检查合并 PDF 时会撞名的 AcroForm 字段。审计输出每份文档的全名、值、默认值、部件及页码。合并为每份来源分配稳定的 `doc1`、`doc2` 等根名，写到临时文件，重读后对照字段和部件，再创建输出文件。

## 运行

需要 Python 3.12。运行依赖为 pypdf 6.21.4，合成样本和测试另用 ReportLab 4.4.9。

```sh
python -m pip install -r requirements.txt
python -B demo.py samples
python -B ledger.py audit samples/one.pdf samples/two.pdf
python -B ledger.py merge -o samples/merged.pdf samples/one.pdf samples/two.pdf
python -B -m unittest -v
```

`audit` 只读取输入，将 JSON 写入标准输出。相同表单字段可以有多个出现在不同页的 widget，审计按字段身份归并并列出各页。两个源文档的终端字段全名相同才构成跨文档冲突。合并后两个 `person` 分别成为 `doc1.person` 和 `doc2.person`。新文件保留字段值、默认值、类型、标志及控件页码、坐标、外观状态、默认字型引用与控件外观资源指纹。输出中可核对来源映射和合并后字段。页码从 1 开始。支持至少两个来源，包括没有表单的普通 PDF。

I/O、输入或验证错误以状态码 2 返回并写入标准错误。输出必须是新路径。合并在重读完整文件并校验后发布；所在文件系统需支持硬链接。审计会输出实际填表值，重定向前请按文件自身的保密级别处理。

## 需求与参照

pypdf 文档直接说明，同名字段在合并后可能使部分数据无法访问，并建议添加上层分组字段。V0 用 ReportLab 分别写入 Ada 和 Grace，实际运行普通合并后，用常规字段 API 只读到两种字段名，而原输入各有两个字段。 [pypdf 的合并指引](https://pypdf.readthedocs.io/en/stable/user/merging-pdfs.html)

- 实读 pdfcpu 的表单列表文档，参照其值与默认值并列呈现的方式。这里把字段清单扩展为来源、撞名组和每个控件的页码。 [pdfcpu form list](https://pdfcpu.io/form/form_list)
- 实读 PDFBox 的 PDAcroForm 文档，参照 `getFieldTree` 从字段树理解层级身份。这里根据树统计跨页控件，并重读合并结果。 [PDFBox PDAcroForm](https://pdfbox.apache.org/docs/2.0.13/javadocs/org/apache/pdfbox/pdmodel/interactive/form/PDAcroForm.html)
- 实读 PDFtk 手册，参照 `dump_data_fields_utf8` 面向脚本输出字段数据。这里提供带版本的 JSON 与合并前后字段映射。 [PDFtk 手册](https://www.pdflabs.com/docs/pdftk-man-page/)

以上参照通过文档比较。样本和验证实际运行了 pypdf 与 ReportLab。

## 适用范围

支持常规文本、按钮和选择字段。加密、XFA、签名字段、无法关联到字段树的控件以及单一源内部无法区分的重名字段会被拒绝。全局默认字体资源按别名并集保存。相同别名指向不同字体结构时拒绝合并。默认外观中引用不存在的字体也会报错。带计算脚本的表单、动态动作与字体以外的全局资源超出验证范围。外观检查比较资源字典及解码流的指纹。像素渲染和交互取决于 PDF 查看器。建议将已发布的 PDF 作为新的编辑副本，保留源文件。

## 迭代与证据

| 阶段 | 目标、改动与证据 |
| --- | --- |
| V0 | 两份合成 PDF 填入不同文字及开关状态，以普通合并暴露名字遮蔽；端到端测试先失败。 [测试输出](evidence/v0-red.txt) |
| V1 | 明确字段树与 widget 身份，命名空间合并并重读验证。4 项测试通过，覆盖真实生成样本、跨两页的两个独立 widget、值与复选状态以及保护已存在输出。 [测试输出](evidence/v1.txt) [合并报告](evidence/merge.json) |
| V2 | 修复第二份输入的字体别名丢失。默认外观的字体选择与合并后的字体并集在重读后核验。 [修复前](evidence/v2-red.txt) · [作者复验](evidence/v2.txt) |
| V3 | 为每个 widget 的外观资源生成可比较的结构指纹，重读时验证字典及解码流仍一致。 [增强前](evidence/v3-red.txt) · [作者复验](evidence/v3.txt) |

独立评审与修复见 [审查记录](REVIEW.md)。
