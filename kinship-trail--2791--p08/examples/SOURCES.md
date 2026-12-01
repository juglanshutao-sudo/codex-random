# 样本来源与分发范围

核查日期为 2026-12-01。默认验收使用随包样本，可在仓库根目录下进入本项目，执行 `sha256sum -c examples/SHA256SUMS` 核对两份上游文件及原创入门样本。

## 随包材料

| 文件 | 来源与用途 |
| --- | --- |
| upstream/pedi-1.ged | gedcom7code/test-files 固定提交中的单人 PEDI 测试。[上游文件](https://github.com/gedcom7code/test-files/blob/4418c40978bdf9e56bbf612558548d670c590816/7/pedi-1.ged) |
| upstream/xref-case.ged | 同一上游的零个体样本。[上游文件](https://github.com/gedcom7code/test-files/blob/4418c40978bdf9e56bbf612558548d670c590816/7/xref-case.ged) |

该上游明确允许复制与分发，仓库附有原许可文本。[固定提交的 Unlicense](https://github.com/gedcom7code/test-files/blob/4418c40978bdf9e56bbf612558548d670c590816/LICENSE) · [随包许可](upstream/LICENSE)

harbor.ged 是本项目独立编写的港城虚构家谱，四个个体与三个家庭涵盖复婚、伴侣异同、子女及显式空指针。mixed.ged、broken.ged、ancestry-cycle.ged、adoption-sources.ged 均为项目自建，覆盖收养、多种断链、祖先环和事件引文。人名、事件与页码均属模拟。

## FamilySearch 官方测试样本

复查所用 GEDCOM.io 提交为 d56ab29d7fc5d7ebdf6c236b80581224283808a9。项目 README 介绍网站本地构建，固定文件树未列 LICENSE、COPYRIGHT 或 NOTICE。两个 GEDCOM 文件内无分发授权声明。该版本官方样例索引将两份文件列为提供测试之用。[固定 README](https://github.com/FamilySearch/GEDCOM.io/blob/d56ab29d7fc5d7ebdf6c236b80581224283808a9/README.md) · [固定样例索引](https://github.com/FamilySearch/GEDCOM.io/blob/d56ab29d7fc5d7ebdf6c236b80581224283808a9/_pages/tools.md) · [官方工具页](https://gedcom.io/tools/)

FamilySearch 说明 Apache 2.0 适用于 GEDCOM 规范及其提供的相关代码；对这两份数据样本的随包分发授权尚未确认。因此发布树提供固定来源、指纹与可选临时获取工具。[FamilySearch 官方授权说明](https://www.familysearch.org/en/help/helpcenter/article/what-is-the-familysearch-gedcom-7-0-standard)

| 可选文件 | SHA-256 | 实测对象 |
| --- | --- | --- |
| [remarriage2.ged](https://github.com/FamilySearch/GEDCOM.io/blob/d56ab29d7fc5d7ebdf6c236b80581224283808a9/testfiles/gedcom70/remarriage2.ged) | 68500c3d3debeaf8c56adc4250bbdf5d135658751febd34ba5666cac62f7f32e | I1 至 I2 两个不同家庭见证。 |
| [maximal70-tree1.ged](https://github.com/FamilySearch/GEDCOM.io/blob/d56ab29d7fc5d7ebdf6c236b80581224283808a9/testfiles/gedcom70/maximal70-tree1.ged) | 94be2a7640c19f57b1d5fc4d06aa8e18c534a83f7f9eb6ed0d187965dc0a7b66 | I4 至 I1 的四条互指原文、@VOID@ 空指针。 |

默认 `sh verify.sh` 只读随包材料。可选工具在文件哈希匹配后调用产品 CLI，比较路径、行号和对应原文。[复核工具](../tools/check_familysearch.py) · [官方原件实测](../evidence/optional-official.txt) · [V1 独立审查](../reviews/review-p01.md)
