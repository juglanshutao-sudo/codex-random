# P05 独立实用软件评审

审查者 `/root/tools_review`，开发责任人 `/root/p05`。2026-12-02 UTC，Linux x86_64 6.18.64、CPython 3.12.14。冻结树 `09597b8a1d4713ca7965daf87e0234bd29f89573`，源码提交 `301cd750121541c67e5357d6c06b6b4e3847f0cf`，登记提交 `f28a89f93367b01e5398cf3ec2f09a278d9bbd05`。逐文件按 git ls-tree 核对 17 个 blob 后，在独立临时目录运行。以下命令从项目目录执行。

## 目标及三项参照

读者选文件、工作人员按盒调取，输出应在分开盒号和实物身份的同时保留实际调阅需要的层级标识。核读 EAD3 容器与描述层级、Yale 同盒文件只需一次调卷、York 的实际申请示例。Yale 支持测试中的按实物归并。York 明确给出档号、accession、盒号、夹号及系列，因而申领单是否保留 accession 可以直接核对。[EAD3 标签库](https://www.loc.gov/ead/EAD3taglib/tl_ead3.pdf) · [Archives at Yale](https://ask.library.yale.edu/archivesatyale/faq/233066) · [York 指南](https://researchguides.library.yorku.ca/c.php?g=679513&p=4793228)

## 已验证

`./verify.sh` 通过 11 个测试。运行 `python pulls.py pull examples/harbor.xml prints proofs exhibits --format json -o harbor-out.json`，Python json.loads 重开，分别得到 HSA0007 三个位置和 HSA0088 一个位置，标签均为 007。选取交叠没有增加份数。`python pulls.py pull examples/needs-review.xml @0 --format json -o bad-out.json` 返回 2，重开仍有实体 Q-99 及 BROKEN_PARENT、MULTIPLE_PARENTS、CYCLE 三项。`python pulls.py pull examples/york-guide.xml air6` 在原样本中带出完整号码。

## 需修复：中间层的 accession 不出现在调卷单

在原样本把 1976-002 移到上级 series 的 unitid，文件本身只保留 218，模拟层级著录。父、子仍有不同用途的真实标识。最小复现：

```sh
python - <<'PY'
import xml.etree.ElementTree as E
n='{http://ead3.archivists.org/schema/}'
d=E.parse('examples/york-guide.xml')
E.SubElement(d.find('.//'+n+'c01/'+n+'did'), n+'unitid').text='1976-002'
d.find('.//'+n+'c02/'+n+'did/'+n+'unitid').text='218'
d.write('accession.xml')
PY
python pulls.py pull accession.xml air6 --format json -o accession.json
python pulls.py pull accession.xml air6
```

CLI 返回 0、READY；文本输出仅有 F0266、218 与 box 007。JSON 的 description_path 只有题名，序列化后找不到完整字符串 1976-002。馆员需要额外回到 XML 查看中间层，可能依据重复盒号调错 accession。`findingaid.py:117` 只生成题名路径，`findingaid.py:204` 只带本层 unitid，`pulls.py:44` 只渲染它。请开发责任人在两种格式中保留层级与其 unitid 的明确对应，并用此输入复验。

初审结论：归并及异常隔离通过，祖先档号遗漏待修复、待新版本复验。仅验证离线单据，未执行预约或真实库房操作。

## 冻结 V3 最终独立复验（2026-12-02 UTC）

冻结树 `e513a1e8d8a507ae34851c56ec87d88fa1414c16`，本目录修订 `2d953a689a149d058152fb2ddd288c4ea0fe896d`。逐个校对 30 个 Git blob 后在隔离副本复验。环境同初审，`./verify.sh` 本次 20 项通过。

- 上轮原始 accession.xml 直接交给新 CLI。执行 `python pulls.py pull accession.xml air6 --format json -o retained.json` 和文本格式，分别得到 fonds/F0266、series/1976-002、file/218。两种格式均保留了中间档号，原问题关闭。
- `python pulls.py list examples/harbor.xml --physical-id HSA0007` 带出 posters、letters、proofs 三条。叠加 `--query I/2` 只剩跨组件引用容器的 letters，保留所属档号。
- `python pulls.py recheck accession.xml retained.json` 返回 0。把原 XML 中 1976-002 改成 1976-003，返回 3，同时指明字节摘要与 `/pulls/0/locations/0/source_path/1/unitids/0/value` 的变化。有一盒、三处待核的 exceptions.json 与原 XML 重放匹配时返回 2，旧版无凭据单据返回 1。

最终复验结论：通过。层级档号、实物条码反查及凭据重放在上述正常和变更输入下均符合已声明的离线职责。责任人仍为 `/root/p05`。
