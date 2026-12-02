# P13 原始评审者对最终版本的独立复验

评审 /root/p02，未参与 P13 实现。目标提交 `9f52f62b7d039217b9ad8080e5ba2b502753ab83`。2026-12-01 UTC，Linux、CPython 3.12.14。自该提交 git archive 提取到 /tmp/fe49-p13-p02-final，在临时目录进行全部测试。7 个单元测试通过。

## 组合重音摘录

复用了 V1 初审时的原始反例 /tmp/fe49-p13-p02/nfkc.csv。第一条记录含 480 个填充字符，末尾为 `cafe\u0301`；第二条是无关记录。用最终 CLI 运行 new、rank --limit 1 --json、show。查询 café 的唯一命中、得分仍是 0.2449687967249802。现在 NFKC 摘录末尾明确包含 café，JSON 中的 excerpt_form 也为 NFKC；show 返回源文的组合重音拼写。此次复验确认原先摘录缺少唯一匹配词的问题已解决。

## 修订对比和重载

运行 benchmark/replay_review.py 生成 1,352 个真实训练标题的 SQLite 会话。复制关闭后的 k.db 为 moved.db，用新进程执行正向和反向 compare，并分别对修订 5、20 的全部文档作 rank --all --limit 2000。记录 c79d92c7534b8aa438a44171843108bc0d2ca6e57b052a1a2c57cc40b8f4321f 在两个时点都未被判读，正向从 1,301 名、0 分升到 585 名、0.034469398789734124 分。statistical 单词项解释了全部差值。反向检查交换了两端分数与名次，名次变化反号，两次报告均按时间顺序保留第 6 至 20 次判读。两次独立全库查询的名次、分数与相应 compare 端点相同。

## 五折真实标题

实际运行 benchmark/evaluate.py --pairs，随后逐字节比较两份输出和冻结证据。1,698 个不重复留出键，45 个纳入项。宏平均 AP 为 0.140870 → 0.186086，Recall@20 为 0.235455 → 0.286970。文件 SHA-256 如下。

- heldout.csv　49db3b9dab3471e907ca88db5804a407c11e87986778ac52ccb22c035478da6d
- metrics.csv　5878b76dcc92f89e6acef5653ae06c8bfce0d8b9c35fed2299a53706591d386f

结论：原始问题在指定版本关闭。修订比较、数据库重载与单主题五折评测通过本次独立复验。
