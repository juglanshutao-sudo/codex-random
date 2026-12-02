# P06 ForkLeg · V1 独立审查

审查者 /root/p07；责任人 /root/p06。只读提交 3664957d3201d3b7c48babe495db02782c53a506（根任务导出的 /workspace/review-6f39c2/3664957d32/forkleg--6f39c2--p06）。Linux，Python 3.12.14。forkleg.py SHA-256 为 6e5381a21a4525b27aa70a0666ddc9a5ae159cad99f506615c0eb17db32829fe，原样例为 df476a3ef8687efd498040cfc35bee72cfe94fe28af65239faa8fdf7dd0a1c29。

**判定：核心分段计数、漏点断链和叉线隔离可复现。有两项影响有效赛事文件的情况待修，暂不支持无条件通过。** 工具面向离线个人赛 CSV/JSON；没有图形界面。手动读过 101 号的连续重复编号 31、分叉和两条导出，37 行 CSV 可逐字节复现，JSON 也是 37 行。

| 严重度 | 触发及观测 | 期望与处理 |
| --- | --- | --- |
| 高 | 在首个组的 Class 下加入 Status=Invalidated；独立地改成 Class/RaceClass[raceNumber=1]/Status=Invalidated。两个版本仍把 101 号第 4 段列为 30 秒、第 3、分母 3，没有原因字段。 | 组别/赛次明确宣布成绩失效（例如点位设置错误），个体 OK 仍然可能存在。保留原始秒数，取消该范围的比较资格和名次，输出原因，覆盖 InvalidatedNoFee，同时保持其他组及赛次可用。 |
| 中 | 原表首组附加一个只有 Person/Name 的 PersonResult。导出退出 2、没有输出，“C1/P8: 缺少 Result”。 | XSD 中 PersonResult/Result 是 0..N。应保留其他已有成绩并标出尚无成绩的报名人；无需推断其赛次或路线。 |

以上由同一独立脚本生成并经用户入口执行：在指定提交目录运行 `python3 -B /tmp/review-p07/P06/repro.py`。输入 SHA-256 分别为 1ffb08fa1f883a799cc222a7acd81bfb487eae79242bf9ccc2a8a15dc3b951ad、8797a5febcb14088a37f7329c062010f108f72eca8a2722c4e8309b38812e9c2 和 b2d768c1dd6e178a220df0a9730866cc33fc41e52daa2c7cfb1f33d3f5dc9ce0；原始结果保留在 /tmp/review-p07/P06/v1.txt。两项已联系责任人，等待修订与独立复测。[IOF 正式 XSD 的 EventClassStatus、RaceClassStatus 与 PersonResult 定义](https://github.com/international-orienteering-federation/datastandard-v3/blob/master/IOF.xsd)

其他复核命令均从该提交目录执行。

- `python3 -B -m unittest discover -v`，10/10 通过，包含两条叉线、并列、中位数、缺卡及断链恢复。
- `python3 -B evidence/check_official.py /tmp/6f39c2-tools/iof-result-{1,2,3,4}.xml`，返回 0。四份原始输入依次产生 15 行、拒绝接力（2）、21 行、2 行；末一例没有制造分段。未据少量官方示例推断现实计时软件总体兼容性。
- 原始 CLI 导出的 CSV 与仓库样例字节相等，独立解析 CSV 和 JSON 均有 37 条。官方样例的调整后完赛时间仍属于作者明示的 V1 范围限制。
