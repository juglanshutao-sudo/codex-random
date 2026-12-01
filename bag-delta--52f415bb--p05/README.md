# 两次交付 · Bag Delta

数字档案员收到重打包的馆藏后，可以用两份本地 BagIt 1.0 交付包回答三个问题。旧路径是否还在？原件字节是否仍出现在新包里？同一内容有多份时，哪些路径需要人工核对？

工具流式读取各包并检查声明的摘要，按路径和 SHA-256 分别对账。结果在终端展示，也可保存为 JSON 并随移交记录归档。任一侧存在摘要错误、漏列文件或缺件，均输出诊断并暂停比较。

## 立即试用

需要 Python 3.9+，仅使用标准库。本批在 Linux 与 Python 3.12.14 下实测。进入项目根目录，运行以下命令。示例生成器需要一个新的或空的目标目录。

```sh
python3 -B examples/make_demo.py sample
python3 -B bag_delta.py sample/before sample/after -o receipt.json
python3 -m json.tool receipt.json
```

示例包含 6 份旧载荷和 7 份新载荷。路线说明移到 maps/ 下，标本表留在原路径但数值发生修改。原来的两份相同标签在新包中变成三份。报告列出旧的 2 个路径和新的 3 个路径，保留六种潜在对应关系。另有一份新入藏说明、一份消失的草稿和一份保持空白的文件。两个包使用不同的清单摘要算法。

```sh
python3 -B bag_delta.py examples/loc-basic examples/loc-basic --json
python3 -B -m unittest -v
python3 -B evidence/replay.py
```

退出码 0 表示载荷路径和摘要相同，标签仍可能变化。1 表示存在经过核验的载荷差异。2 表示输入、验证或输出失败。自动化脚本应分别处理 1 和 2。使用 `-o` 将 JSON 原子替换至两个包以外的位置。使用 `--json` 可将报告送至标准输出。

## 阅读一份对账单

- `before` 与 `after` 分别说明输入、已读取文件数、字节总数、清单算法及错误。无效包的计数仅表示实际读到的部分。
- `comparison.payload_paths` 记录新增、消失、同路径但内容变化的项目，以及未变化的数量。变化项目同时给出两个完整摘要。
- `comparison.content_groups` 只列路径集合有变化的摘要。每一组展示两侧全部路径、份数变化和类别。单一旧路径与单一新路径关联为 `unique_relocation_candidate`。载荷摘要能说明字节一致，无法区分手动搬移和独立复制再删除。重复内容分组也保留两侧延续的路径。某一摘要完全消失或首次出现分别记为 `absent` 和 `introduced`。
- `comparison.tag_paths` 单列包声明、清单、tagmanifest 和其他标签文件的字节变化。相同载荷使用不同算法或交付标签时仍可核对。以上三种视图会描述同一份载荷的不同方面，计数不可相加。

## 核验范围

输入是已落地、只读且在对账期间稳定的目录。检查 BagIt 1.0 声明及标签编码、每份载荷清单的完整性、条目唯一性、所有已列文件的摘要与 tagmanifest 对所有载荷清单的覆盖。支持 SHA-256、SHA-512、SHA-1、MD5，统一对账摘要采用 SHA-256。遇到未知算法会中止比较。支持 RFC 的百分号、换行、回车转义；路径按实际拼写区分，在 Linux 上测试了组合字符。目录必须能在当前文件系统上无损表示。特殊文件和符号链接作为输入错误报告。

每次哈希读取 1 MiB，同时累计本文件所需的全部摘要。文件内容内存开销与文件大小无关；路径、摘要和输出清单占用的内存随条目数增长。工具不下载 fetch.txt 指定的远程内容，缺件需补齐后重跑。checks_passed 仅代表上述交接检查，通过后仍需根据馆藏要求评价来源及描述性元数据。工具未实现机构 BagIt Profile、bag-info 字段语义、数字签名或远程抓取；多进程持续改写的目录请先取得一致快照。

## 需求依据与参照

1. ocfl-py 的示例将一个 OCFL 版本导回 BagIt，再用递归 diff 比较。原例有多个逻辑路径持有相同字节以及重打包造成的标签差异。本工具覆盖双包核对和重复组说明，OCFL 的版本生成与恢复交给上游。[实际阅读的导出核对示例 §1.10](https://oclf-py.readthedocs.io/en/v2.0.2/demo_using_bagit_bags.html)
2. BagIt 1.0 的路径、摘要和完整包规则构成输入契约。协议包含 fetch 和描述性元数据等本工具未覆盖的职责。[RFC 8493 §2–3](https://www.rfc-editor.org/rfc/rfc8493.html)
3. 美国国会图书馆的 bagit-python 文档区分缺件、意外文件和摘要错误。它能创建与验证更多历史版本的包，本工具着重两个已落地包的内容对照。[验证 API](https://github.com/LibraryOfCongress/bagit-python#usage)
4. 仓内附有该馆一致性套件真正的 v1.0/valid/basicBag，与固定版本中的四个文件逐字节相同。复现命令会实际验证载荷摘要与标签摘要。该样件验证格式互操作性；未声称通过整套一致性测试。[原始样件，提交 9ab4870](https://github.com/LibraryOfCongress/bagit-conformance-suite/tree/9ab48705c06664f9f419ca740c728c9f89a61e7c/v1.0/valid/basicBag)

## 版本与证据

负责人 P05，批次 20261202-52f415bb。V0 的问题是不同清单算法、特殊文件名和相同内容多副本能否同时保留。独立探针在真实文件系统上创建 2 对 3 个路径、验证各自声明，再求共同摘要。六种路径配对共享同一摘要，份数增加一。剩下的工作是把这一观察接入双包验收与错误处理。[探针](evidence/probe.py) · [原始输出](evidence/v0.json)

V1 接入双清单与标签检查、路径变化和摘要分组、终端与 JSON 输出。8 个集成与单元用例验证跨算法、路径占位交换、标签变化和失败恢复。端到端脚本保存、重开交付报告，破坏一份载荷后退出 2，补回原字节后再次生成相同报告。固定样件也已复读。宿主运行使用 Python、系统文件接口、GitHub 只读文件接口和公开规范。项目尚待独立审查。[测试记录](evidence/v1-tests.txt) · [交付与恢复](evidence/v1-handoff.json) · [原始样件运行结果](evidence/v1-loc.json)

原创程序、测试及生成示例采用 [MIT 许可](LICENSE)。国会图书馆样件随附[原许可声明](examples/LOC-LICENSE.md)。
