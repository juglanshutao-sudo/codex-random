# 完成事实回写与共同登记独立审计 · 4342bf33

**结论：PASS。** 原审计人 `/root/release_audit` 核验了本次固定记账差量、已经发生的共同登记更新和原始签署保护。本结论不改写 [FINAL-9C3BD8.json](FINAL-9C3BD8.json) 或 [原最终人读签署](FINAL-9C3BD8.md)。

机器结果：[BOOKKEEPING-4342.json](BOOKKEEPING-4342.json)，SHA-256 `02ec1b57fb2e9a26ba3a4f37054c3adf6fb56922ae2bb5fca3e6f390aa1d5146`。实际检查时间为 `2026-12-02T16:48:31.832687+00:00`（UTC）。

## 固定目标

| 字段 | 实际值 |
| --- | --- |
| 本地记账候选 | `4342bf333bf1ca397be95e38ac483ca78232f02d` |
| 完整记账根树 | `834ce493935d6ee2a6b9d0f33de79dfb7e014280` |
| 已创建并由主智能体获取的远端候选对象 | `1db992eca54cb8198d0ace552e8ff58a602dff61` |
| 两候选的共同父提交 | `9c3bd8e4f2113a1e67afa4ac925ce2868b3666e9` |
| 本次独立回读时的 main | `9c3bd8e4f2113a1e67afa4ac925ce2868b3666e9` |
| 本次独立回读的 lab/coordination | `2e9d7cc6f82a83abcbee0a06ef2f8af0e123940d` |

两个候选 commit 的完整根树和父提交均实际核对相同。检查时记账候选尚未进入 main，这一状态在机器报告中明确为 pending；未把创建 commit 对象当作移动默认分支。

## 46 个变化文件的边界

相对已经真实发布的 payload，全部46个变化文件只涉及16份 project.json、本批状态/展示/回执/审计/一次性事实记录脚本和两份全局目录。根 README 未变；本批项目中除 project.json 外的每个路径、模式、对象类型和 blob 均完全相同。

因此，**3,406 个生产文件和24份领域最终报告全部不变**，包含原始证据、媒体和分片。原最终 JSON 保持 SHA `7854ee61d39bf0d34bbe13669efd60d8e0564f6babacbd4bc28b2c6b816eb3f5`，原最终 Markdown 保持 SHA `a3a84df2e391c7d8302bfab10b8a364a7dc1e5c29d6da06c08215942de864cc9`。在固定候选和原审计工作区中均分别检查了这两份字节。

## 16 项完成记录与历史保护

每项 metadata 的 `status=delivered`、`delivery.delivered=true`，均引用真实 payload 9c3bd8e4、原树6accda65、实际回读回执4778fec1和原人审计7854ee61。project_tree 指向该 payload 的实际项目树，canonical及文件数与原签署一致。回读、审计、记录三个时间的先后顺序成立。

每个项目仅允许事实字段变化：status、delivery、更新时间、source_binding.final_remote_equivalence，以及存在时对 verification/validation.independent_review 的交付状态补充。去除这些明确字段后，新旧完整 JSON 语义相同。原作者、版本、研究结论、失败结果、许可、当前24份评审绑定和历史内容未被重写。

state 实为完成16、终审通过16、最终报告24。每槽位的 remote_delivery 与项目 metadata 完全一致；旧 review_assignments、阶段检查点、恢复边界、原始调度与其他历史字段全部保留。旧 checkpoint_scope 另存为 checkpoint_scope_before_delivery。bookkeeping_commit 保持 null，没有预填将来提交，也没有把后续证据归档当成生产创新。

已完整阅读固定的 finalize_delivery.py，并检查两份保存的执行输出：check-only 的 writes_applied=false，实际执行的 writes_applied=true，写入范围正好16份项目元数据加state/progress/release-notes/gallery共20件；两份输出均为16项目、24报告、6个closed Important及290,555,592生产字节。本审计没有再次执行这个一次性转移。

## 目录与展示

全局目录仍为1,183条。非本批的1,167条逐对象相同，417条原keywords保持不变。本批16行仅status与metadata source_sha256变化，source_sha256均与新元数据实字节一致，标题、版本、运行和评审入口等字段未变。

在HEAD始终为4342bf33且tracked工作区始终干净的整合目录中，实际执行原 `python3 -B _lab/catalog/build.py --check`，退出0、stdout/stderr为空。批次展示实为领域终审16/16与已回读成果交付16/16，16项逐行通过，已经链接到原最终审计、主分支回读和完成登记回读。历史0/16与待审记录保留在明确标记的交付前章节，不伪装为现状。

## 共同登记的实际保护

本审计人实际执行只读 `git ls-remote`，得到 lab/coordination 为2e9d7cc6。其父提交精确为64d38286，完整树f5873284与完成回执一致。回执 SHA-256为 `c71570904974847418c947f8f44da140139a2c39c616f561c57c253de55cd127`，固定候选内的回执字节实际匹配。

对64d38286→2e9d7cc6做完整差量检查，修改路径**恰好本批16份registry记录**；其他registry文件及所有历史事件文件完全不变。16件实际Git字节逐一匹配回执SHA。每条status为completed，delivery commit、审计SHA、回读SHA正确。

对每条声明不可变的身份字段，分别与更新前记录和最初认领提交c5d1c1c4比较：batch_id、project_id、slot、owner、name、category、claim_event_id、transaction_id、attempt_id、claim_sequence、原依托提交、purpose、main_user_action、core_mechanism、inputs_outputs、最近邻区别、project_path及replaces_claim_event均相同。原认领序号1124—1139完整，未重新认领或覆盖别人的项目。

## 本轮结论与下一步

本轮未发现Critical、Important或Minor。现有机器报告可用于主智能体对已固定记账树进行正常、带expected main条件的发布。若main发生并发推进，必须按新真实状态保护其他团队，不强行覆盖。

发布后仅需再读取实际main，核对进入主分支的树与本已审记账树等价；随后追加本报告和最终回读证据时，继续保持原签署与生产/领域报告不变。该闭环将另存新记录，不在此预填未来结果。

审计执行脚本：[audit_bookkeeping.py](audit_bookkeeping.py)。所有审计写入仅限本目录，没有Git写操作，也没有重复长算法实验。
