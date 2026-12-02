# P04 独立复现与反例（评审 C）

评审身份为研究复现智能体 research_reproduce，未参与受审实现。冻结提交 73eb2002a5f797a46a9af6fc0f800d40b8563b82。项目目录历史为 0e443cc38d3b35aba9243d1ec7ce388ed91c1f32、f28a89f93367b01e5398cf3ec2f09a278d9bbd05。用 git archive 73eb2002a5f797a46a9af6fc0f800d40b8563b82:bitmap-census--bcb7c28963--p04 解包至干净临时目录。Linux 6.18.64 x86_64，CPython 3.12.14，标准库。

- 运行 README 的两次 cli.py build、一次 check、两次 query，示例全域交集 2，选高位 1 时交集 1。两个文件各 57 B。执行 `python -B test_census.py` 通过八项测试，并用 `python -B experiment.py --out reproduced --repeats 5` 重建。逐字节比较 primary.csv、thresholds.csv、summary.json 均相同。逐行比较 samples.csv 的全部非计时列，240/240 相同，Python 集合语义也一致。逻辑载荷读量下降中位数 87.3684%。
- 真实边界反例：论域 2³²，左集合为 0…2047，右集合为 65536…65551，两集合各自命中不同高 16 位片。分别在阈值 1024、4096 下 encode → Index → intersection，两者交集与 common_chunks、payload_bytes 全为 0。右侧改为只含最大 ID 4294967295，结果相同。对照右侧 range(0,2048,128)，相同源索引下交集均为 16，逻辑载荷为 48/392 B。命中片的有无足以消除工作量优势。零载荷没有计入读取索引目录的时间，不能理解为端到端代价为零。
- P04 研究与实现负责。建议把目录稀疏度和查询命中片数加入深化实验，区分载荷、目录与端到端代价。目前五次计时仅保存每配置中位数，不能从已交付原始表重算每个中位数或查看计时离散度。冻结版主命题使用确定性工作量，已复验通过。新增目录负载或逐次计时待新版复验。
