# Stage evidence

## V0 · Rank boundary

Goal: determine whether the small-class rank rule can preserve ties and admit an empty set at a grid boundary. Enumerated all permutations of four exchangeable scores with a duplicated value. Run `python evidence/probe.py`. At α=1/4 exactly 18/24 permutations included the held-out item, minimum p=1/4, all ties gave p=1. This tests the arithmetic in isolation. [Observed output](probe.txt)

## V1 · Complete offline desk

Goal: train, hold out honest test data, read an external file, review a saved prediction later and carry provenance out of the app. Implemented train/calibration/test splitting, model snapshots, class-rank prediction, three nearest training references, frozen predictions, transactional CSV ingestion and a SQLite decision history. Export includes the source digest, model coefficients and split IDs, test outcomes, raw features, prediction and all decisions. The README records public teaching workflows and their gaps.

Run `python -m unittest -v` and `python evidence/workflow.py` from the product root. Four tests passed covering train-only fitting, disjoint pools, independent quantile checks for the 36 held-out sets, reordered columns, failed batch rollback, reimport, revisions, exports and file collision. Seven separate command invocations exercised actual persistence. On the reported split 33/36 sets covered; the 3 misses all belonged to class_2. Human workflow on row 162 retained the empty set after the final class_2 decision. [Test log](test-v1.txt) · [Report](holdout.json) · [Reopen/export transcript](review-replay.json)

Bounds: Wine has anonymous target classes and a single small region. Review names are self-reported. External format is restricted to a single measurement schema, and range checks only inspect one feature at a time. Classroom review decisions in the replay are scripted demonstrations.

## V2 · 来源与交付边界

独立评审确认原始流程与秩统计无误，发现新写的软件没有自己的许可说明。现增加源码 MIT 文本，同时把训练数据 CC BY 4.0、DOI 和导入资料来源分别带入导出收据。三项来源分开，使导出的证据文件也能保留署名上下文。原模型及预测未重写。

## V3 · 数据接收后的复核顺序

把原模型留存的集合宽度、训练范围和人工状态用于可复现的只读队列，使空集和多候选条目可优先核对。作为专项改进，主智能体在原 SQLite 和 CLI 入口增加了 queue，并保留具体行号与所有原因。新库实跑训练、导入和排序后保存队列 JSON；5 项回归测试覆盖暂缓、完成、再次打开和带已完成项查询。测试集没有用于设置新的模型阈值。
