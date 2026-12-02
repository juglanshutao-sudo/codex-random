# 数据来源

Banking77 由 PolyAI 发布，数据集署名及论文作者见 Casanueva 等《Efficient Intent Detection with Dual Sentence Encoders》(2020)。于 2026-12-01 UTC 查阅并下载。原始数据采用 Creative Commons Attribution 4.0 International，仓内附[完整许可](LICENSE-Banking77.txt)。[固定上游版本](https://github.com/PolyAI-LDN/task-specific-datasets/tree/57ec275d8078af65b7731c2a98be812d844a6d6b/banking_data) · [论文](https://aclanthology.org/2020.nlp4convai-1.5/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

训练和类内留出集抽取 card_arrival、cash_withdrawal_charge、cash_withdrawal_not_recognised、card_payment_fee_charged 四类；未改写英文原文或标签，加入了 row ID 及来源行，使用 JSONL 保存。ID 末尾为 CSV 解析后从零起算的记录号；source 的行数为含表头的逻辑行号。上游 train.csv 的 SHA-256 为 b06e26ac675513959a63135f11b94ea7786ed02da65db93a5650d8838cbc664b，test.csv 为 d12d6e3bc4c3103966ae786dc435913c0c563dfa328f5a3646d0e62cfeeb474d。选后的训练与测试分别为 677 与 160 条。inbox.jsonl 与 review.jsonl 来自本项目原创演示，不属于上游语料。


`other-intents.jsonl` 同样取自上述固定版本的 `banking_data/test.csv`，收录训练四类之外的全部 73 个意图，各一条，共 73 条。保留英文原文和上游标签，另加可回查的 ID 和逻辑行号。该文件供 V3 阈值曲线计数类目外误收，每种意图的样本权重相同。出处和署名同上，许可为 [CC BY 4.0](LICENSE-Banking77.txt)。
