# RevisitCarry · 留存再访

把研究者点选的 WARC 记录交付到另一台离线机器。如果所选记录是省略正文的 revisit，RevisitCarry 会追到实际保存 HTTP 正文的 response，逐条复制依赖链，再把每个成员的来源、位置和校验值写入清单。选择键是完整的 WARC-Record-ID。两个不同 URI 的抓取也可以通过明确的来源指针关联。

## 从一条抓取开始

运行环境为 Python 3.11 或更高版本。主程序与单元测试只用标准库。以下命令从本目录运行，输出目录和正文文件使用新路径。

```sh
python revisitcarry.py export fixtures/a-original.warc fixtures/b-revisits.warc.gz \
  --seeds fixtures/seeds.txt --out delivery
python revisitcarry.py verify delivery
python revisitcarry.py payload delivery \
  --id '<urn:uuid:00000000-0000-4000-8000-000000000003>' --out rain.txt
cat rain.txt
```

示例从四条自制记录中导出三条。2 月 5 日的 revisit 指向前一天的 revisit，后者指向 2 月 3 日的 response。原件包含 29 字节的雨量日志，SHA-256 为 `3d0717ec58b3693236837ca5c47615989c2ad5c5dcb58a98dfef4a5f8c9864ef`。另一条无关抓取留在输入文件。将整个 `delivery` 复制到离线机器后，可重新运行 verify 和 payload。可直接试用随附的 [示例交付目录](examples/portable)。

种子文件采用 UTF-8，每行一个带尖括号的绝对 URI 记录 ID，允许空行及以 `#` 开头的注释。普通非 revisit 记录也可以作为种子。输入路径按 gzip 魔数识别，可混用 WARC 1.0、1.1、未压缩和多个 gzip 成员。以 `python revisitcarry.py --help` 查看入口。

## 绑定来源的规则

| 记录提供的字段 | 查找与验证 |
| --- | --- |
| WARC-Refers-To | 要求 ID 唯一。如果另有目标 URI 和日期，两者必须共同指向该记录。显式指针悬空即返回错误。 |
| WARC-Refers-To-Target-URI 与 WARC-Refers-To-Date | 按完整 URI 和 UTC 时间匹配，再用摘要限定候选。尾随零等价，其他小数秒差异保留。候选仍超过一个时返回歧义。 |
| 只有 WARC-Payload-Digest | 仅考虑相同目标 URI、时间严格早于 revisit、实测摘要相同的 response。多条原件即报告歧义。跨 URI 的数据需要一个明确指针。 |

每条成功链都以实际 response 字节重新计算摘要。支持 SHA-1 与 SHA-256 的十六进制及 Base32 表示。SHA-1 用于核对已有馆藏标签，清单另外使用 SHA-256 识别原始记录、源文件及导出包。原件即使未声明摘要，也可通过实算值匹配。源 WARC 与 HTTP 头、原始 ID、记录块和结尾均逐字节复制，每条记录独占一个 gzip 成员。相同输入名、内容与种子在相同 Python/zlib 环境下可重复得到相同输出，调换命令行输入顺序也可复现。

## 阅读清单、处理失败

成功时 `manifest.json` 的 `records` 列出 `seed` 或 `dependency`、来源文件及 SHA-256、来源**解压后**的起始字节偏移 (`offset`)、原始记录长度和 SHA-256、最终正文的记录 ID (`origin`)。导出包的 `member_offset` 和 `member_bytes` 是**压缩文件**中的区间，供独立读取器获取单条记录。`edges` 记录每一次来源选择的方法。两条种子共用原件时，原件只占一个成员。

```sh
python revisitcarry.py export fixtures/b-revisits.warc.gz \
  --seeds fixtures/seeds.txt --out missing
# exit 2
cat missing/manifest.json
```

结构、选择或依赖错误以非零状态退出。对可解析的种子文件，依赖错误带有种子、已走过的 ID、错误类别，以及可用的候选位置；文件结构错误报告具体解析问题。失败时只发布诊断清单。输出采用同目录暂存和重命名，已有交付目录会得到保护。修复来源后请选择新的输出目录。参见 [悬空引用清单](examples/unresolved/manifest.json)。

## 复核与证据

```sh
python -m unittest discover -s tests -v
python tools/make_fixtures.py
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-check.txt
python tools/spike.py fixtures/a-original.warc fixtures/b-revisits.warc.gz
python tools/check_heritrix.py /tmp/revisitcarry-iipc --fetch
```

最后一条命令从固定 IIPC 修订下载四个示例并核对预置 SHA-256。若已有样本，可传入样本目录并省略 `--fetch`。外部验证依赖 warcio 1.7.5 和 six 1.17.0。2013 年的 Heritrix 样本使用同 URI 摘要回溯；2014 年样本给出了来源 URI 与日期。两组都只导出两条记录，warcio 独立读取的 HTTP 头和正文与输入相同，再次从导出包生成的 WARC 字节相同。删除原件后均以 2 退出。只分发结构与校验结果，原始网页内容留在下载者的本地临时目录。[真实样本结果](evidence/heritrix.jsonl) · [单元测试结果](evidence/tests.txt) · [迭代记录](ITERATIONS.md)

## 格式范围与成本

支持 WARC 标准的 identical-payload-digest 1.0/1.1 profile、HTTP/1.x response、带完整头或空记录块的 revisit。原件的 HTTP Content-Encoding 以封存字节保留。HTTP Transfer-Encoding、截断原件、分段记录、304 专用 revisit profile、ARC、折行的 WARC 头和单组超过 256 KiB 的协议头超出当前范围。未识别的 profile 或不可验证的 origin 会阻止所选链导出。严格的 CRLF 包络、必填字段和长度检查应用于整个输入。普通非 revisit 种子按原记录导出；工具只闭合上述正文引用。网页依赖的样式、图像、请求、warcinfo 等额外记录需另行选择。

索引在内存中保存记录元数据、两种摘要与位置，正文按 256 KiB 块读取。扫描期间计算源文件指纹、记录与正文校验值，在第二阶段按来源及偏移顺序复制所需记录。gzip 源中的提取需从流头解压至相应位置。索引内存随记录数增长。verify 可仅凭交付包重算闭包、成员范围与校验值；来源文件名、源文件校验值与绝对来源偏移须结合原始馆藏复核。命令预期输入在运行期间保持稳定。

## 使用场景与项目对照

- 斯坦福 Web Archive 服务的调试指南记录了 replay 无法正确定位 revisit 正文的情况，Common Crawl CDX Toolkit 也记录了 WARC 导出中改进 revisit 处理的需求。[Stanford Debugging](https://github.com/sul-dlss/was-pywb/wiki/Debugging) · [CDX Toolkit，Apache-2.0](https://github.com/commoncrawl/cdx_toolkit)
- 挪威国家图书馆的 Warchaeology 已通过 redupe 审计依赖并生成按年、月或日划分的可回放集合。本工具从任意一组原始 ID 出发，为每条导出成员保留来源区间和链路。[Warchaeology，Apache-2.0](https://github.com/NationalLibraryOfNorway/warchaeology)
- pywb 解释了回放时将 revisit 的头与来源记录的正文结合，以及利用 URI、日期和摘要查找来源。本项目保存这些头，可离线提取正文；真实样本用 warcio 做独立对读，未运行 pywb 浏览器回放。[pywb 查找与回放，项目 GPL-3.0](https://github.com/webrecorder/pywb/wiki/PyWb-Record-Lookup-and-Revisits)
- warcio 提供流式解析、偏移提取与摘要检查，本项目在 V0 spike 与外部对读中调用它，主程序逐字节复制原始包络。[warcio，Apache-2.0](https://warcio.readthedocs.io/en/latest/)
- 规范与样本归 IIPC 项目及其来源权利人。原始 fixture 的雨量日志、WARC 记录与生成器专为本项目编写。[WARC 1.1](https://iipc.github.io/warc-specifications/specifications/warc-format/warc-1.1/) · [固定样本修订](https://github.com/iipc/warc-specifications/tree/2410876b6159911d381a5649c07de8c2cc52f23e/specifications/warc-deduplication/samples)

## 与源馆藏对证

接收方只带交付包时使用 `verify`。若原馆藏和独立种子清单仍可取得，可进一步重算依赖闭包，核对每条记录的来源文件、解压偏移、原始长度、摘要和指向的最终原件：

```sh
python revisitcarry.py audit examples/portable fixtures/a-original.warc fixtures/b-revisits.warc.gz --seeds fixtures/seeds.txt
```

随附样例由两份文件重建三条记录的依赖链。URI 和日期指向中间 revisit 时，会按外层所要求的算法对最终正文字节校验；中间记录可以使用另一种摘要算法。对带 HTTP Content-Length 的正文，记录内部的有效长度必须一致。该工具支持其文档所列的 HTTP/1.x 独立响应；不支持的传输编码会报告原因。源馆藏版本或独立种子发生变化也会留下可检验的差异。[源馆藏核验](evidence/source-audit.json) · [Heritrix 互操作复测](evidence/v3-heritrix.jsonl)
