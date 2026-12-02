# Script Link · MARC 880 书目字段对照

编目员复核多文字书目记录时，两个字段中的 `$6` 必须能互相指回。本工具读取 MARCXML，在每条记录内核对字段标签和两位关联编号，列出原文、平行文字和可定位到子字段的诊断。多个 880 可共享同一个常规字段。保留编号 00 表示编目员有意单列这一字段。

## 快速使用

在本目录运行。Python 3.12.14，仅使用标准库，命名导出使用支持硬链接的文件系统。

```sh
python script_link.py examples/collection.xml
python script_link.py examples/collection.xml --format json -o audit.json
python -m json.tool audit.json > /dev/null
python script_link.py - --fail-on-findings < examples/collection.xml
python -m unittest -v
```

示例中的《桥边》有简、繁两个平行字段，保留了两次出现的分册题名 `$p`。第二条记录再次使用 01，它的阿拉伯文字段排在常规字段前面。第三条记录留下编目错误供练习，包括 245 指向 880，而 880 却回指 100。样本的完整输出见[逐字段对照](evidence/concordance.txt)和[结构化报告](evidence/concordance.json)。

默认输出 UTF-8 文本，`--format json` 输出完整索引。无名输出写到标准输出，`-o` 创建新文件。生成报告后通常返回 0。开启 `--fail-on-findings` 后，存在诊断时返回 1 并保留完整报告。输入格式或文件操作失败返回 2。输入可以是带 MARC21 slim 命名空间的单条 record 或 collection；解析器支持不同的 XML 命名空间前缀。

## Reading the concordance

Each record carries its 001 values for display and a distinct document-position XPath for identity. Bind the prefix `m` to the URI in `xpath_namespaces` when locating a finding. The index retains fields that declare `$6` and every 880. It preserves the original subfield order and text returned by the XML parser, including empty values, repeated codes and logical right-to-left text. Byte-level XML formatting is outside this representation.

| Status | Meaning and next action |
|---|---|
| paired | One regular field and one or more 880s agree on tag and occurrence. Compare their actual text in the concordance. |
| intentional-00 | The 880 declares an intentional standalone representation. Each 00 is independent. |
| missing-base / missing-alternate | One side declares a nonzero occurrence and the reciprocal side is absent. Inspect the source record before editing. |
| tag-conflict / ambiguous-base | Targets disagree or multiple regular fields claim the number. Review the entire set using the listed paths. |
| invalid-link / invalid-member | A missing, repeated, misplaced or malformed declaration needs review. A recoverable header on an invalid declaration also flags the affected set. |

The JSON groups list candidate regular and alternate paths. Only `status: paired` confirms a reciprocal set. The findings include a location, related field paths and English/Chinese descriptions. Summary counts distinguish groups, fields and diagnostic messages. Repeated declarations or competing bases can produce several messages. The input uses numeric bibliographic data-field tags and one-character indicators. The audit checks MARC-8 codes and the lexical form of optional ISO 15924 identifiers; registry assignment, indicators appropriate to individual tags, language, transliteration accuracy and script detection require separate review. For a valid declaration, `links[].orientation` is `rtl` with an explicit `/r`. With the orientation suffix omitted, an 880 has the MARC default `ltr`; a regular field has JSON `null` because its usual direction depends on the primary script. The original declaration remains in `raw`. Text groups list their members in source order.

## 大批量导出

命令行逐条读取 record，完成当前记录的关联核对后将正文写入临时文件。解析到文档末尾才发布完整报告。标准输出使用系统临时目录，命名导出使用目标目录。命名导出组装期间应预留约两倍报告大小的可用磁盘空间。内存开销取决于单条记录及其诊断的大小。Python 函数 `audit(source)` 返回整个报告对象，适合小文件。

在 Linux 和 Python 3.12.14 上，每条含一组双文字标题的合成输入从 120 条增加到 12,000 条时，V3 导出进程的峰值 RSS 在 11,904–12,032 KiB 之间。12,000 条的 JSON 输出为 23,611,425 字节，每条的编号、文字、分组和路径均已复读核对。同规模 V1 使用 229,888 KiB，耗时 1.49 秒；V3 使用 12,008 KiB，耗时 1.96 秒。用 `python evidence/scale.py` 可在 Linux 上重测。[V1 数据](evidence/scale-v1.json) · [V3 数据](evidence/scale-v3.json) · [测试条件与限制](evidence/iterations.md)

## Charter and acceptance

20261201-heliograph-4e0021-P07 · category C · /root/marc · script-link--4e0021--p07. Intended user: a cataloguer reviewing a bibliographic MARCXML export before loading it into a catalogue. The product is a read-only, offline CLI. The source observation is OCLC's Connexion support article documenting a real paired-field failure. The inference is that explicit reciprocal links and source positions can shorten an export review. No user study or demand estimate is claimed.

1. For one regular field and two correctly targeted 880s in different scripts, return one concordance group in source order, including indicators and every repeated subfield.
2. Permit occurrence 00 on an 880 independently of every other 00. Reset all indexes at each record, including when multiple records share their control number.
3. Distinguish absent reciprocal, conflicting tag, duplicated base, missing/repeated/misplaced/ill-formed linkage. Never infer a match from proximity or shared digits alone. Provide a namespace-bound XPath for every diagnosed location.
4. Produce a machine-readable JSON export and a readable bilingual concordance. Preserve the input and pre-existing named output, including when parsing fails late. Demonstrate each outcome from a redistributable example.

## Source notes

Inspected 2026-12-01. These references informed the design; no source code, catalogue text or sample record was copied.

- The Library of Congress defines reciprocal links and the special case for an 880 without an associated field. Its examples explain individual fields; they do not provide record-level checks. [MARC 21 field 880, October 2007](https://www.loc.gov/marc/bibliographic/bd880.html)
- Appendix A specifies the first position of $6, record-local numbering, multiple graphic representations and the MARC-8 or ISO 15924 code forms. It supplies the rules; staff still need field addresses and evidence for each exception. [Appendix A, November 2018](https://www.loc.gov/marc/bibliographic/ecbdcntf.html#subfield6)
- OCLC documents a Connexion pairing problem involving non-Latin text in both fields. That support advice concerns a specific editor. Script Link checks declared bibliographic linkage across exports. [OCLC support, page 62644](https://help.oclc.org/Metadata_Services/Connexion/Connexion_troubleshooting/Why_are_my_paired_fields_not_linking)
- In the documented pymarc 5.1.2 implementation, get_linked_fields searches 880s by shared occurrence. Its convenience return value does not explain a wrong target field or a collision between regular fields. [pymarc source](https://pymarc.readthedocs.io/en/stable/_modules/pymarc/record.html#Record.get_linked_fields)

## 独立复验

[首次独立评审](reviews/independent.md) · [最终复验](reviews/final.md)
