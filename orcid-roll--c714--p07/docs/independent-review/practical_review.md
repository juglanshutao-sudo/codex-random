# P07 · 署名核对簿

独立审阅者为 /root/practical_review。冻结提交 `a5d9d3ea95fd22918cee495036879ac2f6a16e28`。环境为 Linux x86_64、Python 3.12.14。审阅者未开发或修改该项目，功能试运行和变更样本均在审阅者的私有临时目录。

**初审结论：需要修复。** 示例的作者位置保存完整，人员和团体共用同一有效 ORCID 时漏掉了本应隔离的冲突。

运行 `python -B audit.py examples/public-crossref.json examples/control.json examples/clash.json -o /tmp/c714-practical/P07/report`，逐文件比对 examples/report，并重开 id_conflicts.csv。7 条作品、72 个位置、20 个有效的不同 ID、1 组跨拼写及 2 个隔离位置与示例一致。6 项作者测试通过。独立从 api.crossref.org/works/{DOI} 取回来源中列出的 NumPy、AlphaFold、Better Figures 三条记录，逐项比对 author 的 given、family 和 ORCID，26、34、3 个位置全部与快照一致。来源页说明了公共书目元数据和虚构控制记录的区别，并给出 ORCID 校验标准参照。

**高优先级 · 同一 DOI 上跨类型的 ID 重复未隔离。** 独立 JSON 输入含作品 10.0000/a 的两个署名，分别为个人 Lena Hu 和团体 The Shore Survey，二者上报同一个校验有效 ID 9999-0000-0000-0019（团体使用 https://orcid.org/ 前缀）。作品 10.0000/b 的单个署名 Max May 也上报该 ID。运行 `python -B audit.py /tmp/c714-practical/P07/person-group.json -o /tmp/c714-practical/P07/collision`，summary 给出 0 冲突、0 隔离，id_conflicts.csv 仅有表头，variants.csv 把 Hu 和 May 列为同一个实体的异名。audit.py 在检查同作品碰撞前清除了团体规范化 ID。请保留有效 ID 的原始断言以参与同作品重复检查，隔离受影响的位置，并继续将团体独立处理。

## 独立复验

**第一次复验仍需修复。** 冻结提交 `01a90097f82fe6f1405c98de6826d7439b270058`。普通三输入演示全部输出与原报告逐字节一致，7 项测试通过。重复运行原始跨类型冲突输入，现正确保留 3 个实体、隔离 2 个位置、0 个异名组。但 summary.json 将一个 DOI 与同一个 ID 的冲突计为 2 组，id_conflicts.csv 团体行中的规范化 orcid 为空。请给冲突报告两个位置都使用相同的有效断言 ID，并按该键计数，保留 signatures.csv 中团体单独成实体。

**第二次复验通过。** 冻结提交 `bfe69c4fc51f351c90dc133af4354ba13185859b`。以同一份 person-group.json 重跑并重开 summary、冲突和署名三张表。1 组冲突、2 个隔离位置、3 个实体、0 个异名组。两个冲突行的规范化 ID 均为 9999-0000-0000-0019，位置清单均为 1 2。组织的署名行保留原始 URL 和独立实体，另一作品的有效 ID 仍独立归组。三输入正常演示的全套输出逐字节相符，7 项测试通过。此轮变更仅影响冲突行，公共来源核对结果适用。
