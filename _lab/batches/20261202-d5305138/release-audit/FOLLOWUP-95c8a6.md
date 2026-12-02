# 原人后续交付审计 · 95c8a6a9

审计员仍为 `/root/release_audit`，未参与生产实现。固定检查点：`95c8a6a93df8ccce39e3c556e40dfd35f6e82e46`。本次核对的是新增评审、元数据、发布说明和展示，不重新重复已充分覆盖的领域算法长实验。

## 结论

**新增完成门核对通过：15 / 16 项最终领域评审通过，23 / 24 份最终报告，六个 Important 均由各自原评审关闭。RA-M001 由本原审计员核对实际发布政策后关闭。**

**P13 仍是唯一待终审项目；完整交付仍为 0 / 16。** 最终候选、默认分支整合、全部正常路径的远端保存及实际回读不在本检查点中预先判定。

## 生产版本没有变化

将固定检查点的全部 16 个项目与已经逐文件 SHA-256 审计的 `cb1977c644db69e08d3b51a6bfe82b93224fc299` 比较。仅排除既定 bookkeeping 范围，逐一比较路径、Git 模式、对象类型和 blob 身份。

**3,406 个生产 canonical 文件全部不变；新增、缺失、内容或模式变化均为 0。** 因而 16 个完整 canonical SHA-256 保持先前结果。P16 仍为 283 文件，摘要 `50fffbe2f1f1e7621021340bcdde15cb220cb3793f7e30801e9663e44c831158`。本次没有把仅排除源码的作者清单替代完整 canonical。

## 23 份原始报告与元数据逐项相符

实际读取每份 `current_review.reports` 所指向的固定 Git JSON，重新计算报告原始字节的 SHA-256，核对 reviewer 身份、verdict、reviewed commit、项目 tree、canonical 摘要以及 metadata 中的报告摘要。23 份均一致。P16 报告使用包含身份与实施参与标志的 reviewer 对象，元数据正确提取其 `/root/review_creative` 身份；本审计按实际结构核对，没有将对象结构不同误判为另一评审员。

四个研究项目各有三个不同评审；其余已审项目各有一个独立评审。16 项的 current review、完成评审人数和 status 一致；15 项为 `reviewed_pending_integration`，P13 为 `implemented_pending_review`。P13 的 final report 列表为空，canonical 审查绑定为 null，没有把作者冻结或旧报告填成新终审。

所有项目的 `delivery.delivered` 为 false，`main_commit` 与 `remote_readback` 仍为 null。批次 state、release-notes 与实际报告的 15 项 / 23 份 / 0 交付计数一致。历史作者待审字句被保留在明确标为历史的 metadata 区域；当前字段已更新。发布说明与展示入口也解释了冻结 README 的阶段语境。

机器记录：[followup-95c8a6/audit.json](followup-95c8a6/audit.json)。

## 六个 Important 的原人关闭关系

另独立读取原始 finding 报告和最终报告，确认同一 finding ID 在两端存在、最终状态为 closed，并且原报告和最终报告的 reviewer 身份相同。保存了两份报告的真实文件摘要。

| Finding | 原报告与最终报告的同一 reviewer | 最终状态 |
| --- | --- | --- |
| P08-OPS-V3-001 | `/root/review_ops` | closed |
| P11-SYS-001 | `/root/review_systems` | closed |
| P12-SYS-001 | `/root/review_systems` | closed |
| P14-CR-001 | `/root/review_creative` | closed |
| P14-CR-002 | `/root/review_creative` | closed |
| P16-CR-001 | `/root/review_creative` | closed |

[原/最终报告身份与摘要对照](followup-95c8a6/original-closure-provenance.json)。这些闭合均保留原评审的新执行证据；本交付审计的散列检查不被称为重新执行了其全部算法探针。

## P16 的新增独立原始证据

实际完整读取 P16 最终 Markdown 报告，检查其从纯跟踪文件恢复、原 gap 篡改触发、邻域负例、真实续算、全片解码、主账本与新小网格实验的范围表述。它明确没有重新渲染整个主分辨率影片、没有实时播放或物理打印，也明确将 root 的分片包装贡献列为作者侧贡献。

对 JSON `evidence_files` 列出的 **116 个文件、6,065,339 字节**逐一从固定 Git blob 读取并核对长度和 SHA-256，全部一致；未要求已经明确清理的临时大型 checkout/数组副本继续存在。报告摘要为：

- JSON：`2dab059b58ff03673e3a902eb05c2189642b6e9fededbd67f148eca90cfc3f6d`
- Markdown：`12b3d79e68904cebc10933bb9980928b4341a20347fac61b74ee80fa641c8cd0`

发布说明保留了两种计算精度得到的 FCT 质量残差统计（作者 5.0242e−15、独立 long double 5.1172563e−15）、累计投入分母、2.807 倍本次输运成本及细纹损失，没有把二者强行改为同一个数字或普适优越性结论。

## RA-M001 关闭与展示链接

实际保存的 `release-notes.md`“保存、复现与许可边界”明确：P01—P06、P16 没有单独 LICENSE/COPYING/NOTICE，发布记录不新增开放源码许可，也不因源码可读而推定额外复用授权；已有项目许可和第三方库、字体、引用作品的原条款分别适用。16 个 `license_record` 与该政策及实际 license 文件存在性一致。

**RA-M001：closed，由 `/root/release_audit` 关闭。** 这是将权利边界说明清楚，没有擅自给未声明许可的项目加许可证，也没有改变任何生产 canonical。

展示页与发布说明共 **239 个相对链接**逐一解析到该固定 Git 树，缺失 0。14 个图像链接均为真实存在的 PNG blob，文件头、摘要和长度已记录。CLI 项目 P05/P06 没有被要求制造不相关 GUI 图片。展示文字清楚区分领域终审与完整远端交付。

## 留待最终候选的门

1. P13 原 reviewer 最终报告及 Minor closure，继而更新该项目 metadata、批次 state、发布说明和展示。
2. 上传对象按本来项目路径归位，最终原始评审证据和本审计材料完整保存；临时传输文件的存在不能替代项目目录。
3. 从届时最新主分支整合并独立检查旧目录记录、keywords、手写说明及本批 16 项。
4. 对最终默认分支执行实际远端读回和源/评审对应检查，再签发最终交付结论。

本报告未新增 Critical、Important 或 Minor finding。最终交付审计继续 pending，后续仍由本原审计员进行。
