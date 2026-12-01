# 样本出处

2026-12-01 通过 GitHub 取得公开测试文件。保留原始 BOM 与换行，文件指纹在 [SHA256SUMS](SHA256SUMS)。从项目根目录执行 `sha256sum -c examples/SHA256SUMS` 可逐个校验。以下链接固定于获取时的提交。

| 本地文件 | 来源及用途 |
| --- | --- |
| upstream/remarriage2.ged | [FamilySearch 样例](https://github.com/FamilySearch/GEDCOM.io/blob/d56ab29d7fc5d7ebdf6c236b80581224283808a9/testfiles/gedcom70/remarriage2.ged)，离婚、再婚和复婚形成多个家庭记录。Git blob ba2611316bc7fb92c9a24f21cd0e8037c9102414。 |
| upstream/maximal70-tree1.ged | [FamilySearch 样例](https://github.com/FamilySearch/GEDCOM.io/blob/d56ab29d7fc5d7ebdf6c236b80581224283808a9/testfiles/gedcom70/maximal70-tree1.ged)，家庭指针、多个姓名和空引用。Git blob 188b4aca5c24bb397996c5e1cb1e345216757669。官方工具页将以上两个文件发布为开发测试样例，版权按上游说明，仓库未在样本目录提供单独许可文本。 |
| upstream/pedi-1.ged | [gedcom7code 样例](https://github.com/gedcom7code/test-files/blob/4418c40978bdf9e56bbf612558548d670c590816/7/pedi-1.ged)，仅子女有记录时的 FAMC.PEDI。 |
| upstream/xref-case.ged | [gedcom7code 样例](https://github.com/gedcom7code/test-files/blob/4418c40978bdf9e56bbf612558548d670c590816/7/xref-case.ged)，文件包含提交者与说明，没有个体。以上两个文件随附上游 [Unlicense](upstream/LICENSE)。 |

mixed.ged、broken.ged、ancestry-cycle.ged 为本项目手写的虚构回归数据，分别用来验证两个家庭中的收养边、多种断链及三人祖先环。档案名称与页码均为测试数据。

adoption-sources.ged 是本项目为 V3 来源追溯测量手写的虚构家系。两份家庭中有三位被点名的收养方，分别引用三份虚构记录；另外加入一个悬空引文检验隔离。完整期望行集位于 experiments/source_coverage.py。
