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
