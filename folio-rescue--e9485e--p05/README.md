# Folio Rescue · 档案历史版本回取

一份 OCFL 保存对象可以用同一份磁盘内容表示多个文件名，也可以在新版中沿用旧版数据。档案员选择要移交的版本后，Folio Rescue 按当时的目录和文件名恢复内容，依据对象原有摘要逐份核验，再生成接收方能独立验证的 BagIt 1.0 包。遇到坏副本会尝试库存登记的其余副本，回执列出实际来源与跳过的原因。

牛津大学图书馆介绍了这样的灾备场景：ORA 保存层保留了管理层无法提供的完整历史版本，管理系统发生故障时可从文件系统恢复。我们把其中的“恢复单个历史对象”落实为离线工具，移交格式选择了 BagIt。[ORA 公开报告，第 48 页](https://ora.ox.ac.uk/objects/uuid%3A00794438-f52f-4657-bf9c-674b9ca2d127/files/rdr26z008f#page=48)

## 从示例开始

在本项目目录运行以下命令。需要 Python 3.11+、Linux、具有区分大小写和原子 renameat2 支持的本地文件系统。运行时仅用标准库。输入为静止、可读的单对象目录；目标的父目录须已存在，空间能容纳展开后的逻辑文件。示例对象为原创的虚构雨量站档案，涉及两版目录重组、复本、空文件及记录更正。

```sh
python3 rescue.py versions example-object
python3 rescue.py check example-object --version v001
python3 rescue.py restore example-object ./field-station-v2 --version v002
cat ./field-station-v2/recovery.json
python3 verify.py
```

第三条命令首次生成包，再次执行会返回已有目标错误。省略版本时取 head，零补齐的版本号按库存原样输入。示例 v002 将一份现场记录映射为 images/note 17.txt 和 readers/note.txt，新目录 catalogue/记录.txt 包含修正过的 12.4 cm 水位。v001 则保留 12 cm、旧文件名和一个空文件。

所有子命令向标准输出写 JSON。退出码 0 表示版本列表可读、请求的状态可恢复，或包已发布；1 表示存在缺失的内容，报告中 unrecoverable 列出每个受影响的逻辑路径；2 表示无效库存、版本、目标或文件系统错误。check 仅回报所选版本的可恢复性，并在每组内容找到首份可用副本后停止。它不会扫描无关内容或检验每一份冗余副本。

## 恢复与交接

1. 读取对象根 inventory.json、OCFL 声明和摘要旁车。验证版本序列、散列键及物理/逻辑路径无歧义。选定版本的 state 给出逻辑名，manifest 给出候选副本。根库存记录的晚期副本也可挽救早期状态，相同摘要保证交付字节一致。
2. 按物理路径字典序尝试副本，分块读取，同步计算库存要求的 SHA-256/512 和交接 SHA-256。单个文件的内容内存缓冲为 1 MiB，数量众多的清单项仍需内存。命中后才为所有逻辑名写入完整副本；回执按原摘要关联每个逻辑名、实际来源及已尝试的失败项。
3. 完整包包括 data/、标准声明、Payload-Oxum、SHA-256 载荷清单、recovery.json 和保护全部标签的标签清单。先在目标同卷临时目录构建，正常返回失败时清理，发布使用 Linux RENAME_NOREPLACE。目标与源对象分离，发布也拒绝抢先出现的目标。非正常断电有可能留下 .folio-rescue- 临时目录。
4. 接收方可用 bagit.py --validate 对传输文件和标签进行校验。RFC 8493 要求文件名中的 %、回车和换行单独编码；版本 1.9.0 的 bagit-python 对字面百分号的转义实测会拒收，可选支持此条款的接收工具。Folio Rescue 按 RFC 保留原始逻辑名。[RFC 8493 §2.1.3](https://www.rfc-editor.org/rfc/rfc8493#section-2.1.3)

输出回执能追踪到库存和内容摘要。保管链若要求证明库存自身的来源，还需外部可信副本或签名。验证范围覆盖所需的根库存和所选版本的内容，未提供完整 OCFL 审计、云对象存储读取、权限/时间戳恢复或断电持久性保证。路径保留源端 UTF-8 拼写，目标及接收端需支持这些名称。

## 实测及对照

| 参照与查看方式 | 采用的能力与检验结果 | 差距或边界 |
| --- | --- | --- |
| OCFL 1.0/1.1 规范、官方正反例及实际运行 | 1.0、1.1 共 22 个正例对象、36 个版本，全部逻辑目录和内容与独立参考实现回取一致 | 此工具读取与交接单个版本；可用 OCFL 专用验证器检查历史库存及附加 fixity |
| ocfl-py 2.1.0，源码和 CLI 实跑 | 参考实现已能直接导出 BagIt；用它提取各版本作为逐路径、逐字节对照。单独运行 extract 时，破坏源文件后生成的包仍通过接收端验证；本工具在回取时按旧库存检查 | 参考实现还覆盖创建、更新、远端和规范验证，本项目专用于救援移交 |
| Library of Congress bagit-python 1.9.0，源码及独立验证 | 36 个版本的交付包均通过独立接收端验包；对照中对已打包文件做等长替换，验证器报出预期与实际 SHA-512 | 百分号边例另测，结果见上；无完整第三方接收系统部署实绩 |
| rocfl 文档，未安装 | 其 log/show/cat 提供查看历史与按版本读取文件的参照。本工具从 versions、check 到 restore 连续完成同一对象的回取 | 无 S3 索引、仓库级 diff 或提交管理 |

资料与许可：OCFL 规范及官方夹具标示 CC BY 4.0；ocfl-py 为 MIT，bagit-python 为公共领域声明。外部工具及官方文件仅用于测试，项目示例与实现为原创。rocfl 仅引用公开使用文档。[OCFL 规范](https://ocfl.io/1.1/spec/) · [官方夹具固定版本](https://github.com/OCFL/fixtures/tree/d323fc207126becec066998b43408d998bf0fb1b) · [ocfl-py](https://github.com/zimeon/ocfl-py) · [bagit-python](https://github.com/LibraryOfCongress/bagit-python) · [rocfl](https://github.com/pwinckles/rocfl)

## 验证记录

**V0，验证损坏发生的位置。** 对官方 spec-ex-full 的第二版，分别在打包前、打包后等长修改 XML。打包前改动获旧组合接收但与官方期望不同，打包后改动被接收端识别。因此 V1 把核验放在从源文件读取的同一遍 I/O 中。[实验脚本](evidence/baseline.py) · [实际输出](evidence/baseline.json)

**V1，形成可移交的完整历史版本。** 示例原件通过 ocfl-py 对象验证并给出零补齐的 W001 建议。离线测试覆盖跨版本、坏首副本回退、全部失败后重试、路径冲突、源软链、目标保护、字节/清单和特殊文件名。官方夹具通过版本回取交叉核对和独立 BagIt 验包，合计恢复 65 条逻辑文件记录。[独立验证脚本](evidence/interoperability.py) · [逐版本输出](evidence/interop.json) · [示例回执](evidence/example-receipt.json)

外部接收与基线可在独立虚拟环境中复现。将 FIXTURES 指向固定版本的 OCFL/fixtures 检出目录。普通用户无需安装这些开发依赖。

```sh
python3 -m venv /tmp/folio-check
. /tmp/folio-check/bin/activate
python -m pip install ocfl-py==2.1.0 bagit==1.9.0
python evidence/interoperability.py "$FIXTURES" "$(command -v ocfl-object.py)"
python evidence/baseline.py "$FIXTURES" "$(command -v ocfl-object.py)" "$(command -v bagit.py)"
```

20261201-e9485e 批次，P05。项目负责人为 P05 实现者。V1 进入独立评审，尚无生产库操作或真实接收单位采纳数据。

### V2 恢复大文件及同内容多文件名

根据独立接收方的实测，将 SHA-256 库存、大于两块的 2,201,353 字节载荷和两个 Unicode 逻辑名组成永久回归样本。测试重新读取包的两个结果文件，确认共 4,402,706 字节；原对象截去最后一个字节时，另一个目标不会发布。[评审记录](docs/reviews/p10.md) · [运行结果](evidence/v2-acceptance.txt)

### V3 查找坏掉的备用副本

灾备演练还需要知道第二份副本是否可用。执行 `python3 rescue.py check example-object --version v002 --all-copies`，可以检查目标版本涉及的每个物理副本。回执的 replica_audit 列出实读数、通过数和失效路径；同内容的多个逻辑文件名仍按实际恢复规模计数。默认检查仍会在找到第一份好副本后结束。仅备用副本受损时保持 recoverable 和退出码 0，所有副本失败时为 incomplete 和退出码 1。[正常样本回执](evidence/replicas.json) · [损坏备用副本回归](evidence/v3-acceptance.txt)

作者 P05，V2/V3 由主智能体结合 P10 的独立验收补充。
