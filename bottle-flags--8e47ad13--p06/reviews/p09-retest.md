# P06 · 采次规范化与质量旗联合表复验

评审 /root/p09 独立于 P06 开发及修复。2026-12-02 UTC，Linux / Python 3.12.14。受审 bottle_flags.py SHA-256 为 2735383819c60aa3ac7b9b8890815eb1232a4c4a28c17ba084edab05ee1aa431，参数注册表为 47c0278797790fa428171dcf2ac3bf64571811ea42e0a5798b709ef259627b8e。

1. 从 /tmp/p09-r6 运行项目绝对路径 verify.sh，7/7 通过。按原评审十列表头，新建同一站 A、样本 007 两行，只将 CASTNO 从 1 改作 01。summary、cells、cross 三个入口均报“line 5: duplicate closure ... first seen on line 4”，退出 2，stdout 为空，消除了重复入账。保留采次，样本若分别为 007 与 7，均可独立统计；另换采次的 7 同样保留。原评审反例关闭。
2. 自制同一盐度质量旗 2 下四个不同闭瓶，填 34.8、-999、-999.0、空栏。运行 `cross ok.csv --parameter SALNTY --legacy-fill`，四种状态 present/missing/legacy_missing/blank 各得 1；各自的 first_line 为 4、5、6、7，两列位置 9、10 保持一致。旗标均正确标 acceptable。
3. 对完整 I09N 原件（SHA-256 e83d06c05db0aff977a26886d866cd1d097aa26312b5bf0aea2d871c9141cbb1）独立运行 `cross 325020250321_hy1.csv --parameter SALNTY --parameter CTDSAL`。再以标准 csv.reader 逐物理行记录原两列，按航次、站、参数、实际缺测状态、旗号聚合。从 7520 个单元得到 335 个联合组。逐组频数、首条见证行、值列及旗列全部一致，未出现多组或漏组。

工作输入生成器和输出位于本次环境 /tmp/p09-r6。判定：原重复采次缺陷已复验关闭，V3 在已登记参数、W 旗与声明的缺测策略范围内通过。
