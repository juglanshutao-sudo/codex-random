# P07 · V1 独立工作流评审

评审人 `/root/workflow_audit`，未参与实现。2026-12-03 从 `e4393d45ccf0041974a847a1bb7a905ce2e54905` 以 `git archive 提交:项目目录` 导出独立副本；Python 3.12.14。联合补位、最优性及搜索预算状态均通过，院校名称录入有一项提示缺口。

## 实际操作与独立基准

```sh
python panel.py samples/cross-room.json
python panel.py samples/wwdc-r1.json --absent 1-C --json > wwdc-out.json
python panel.py samples/shared-chair.json
python panel.py samples/cross-room.json --budget 1 --json
python panel.py samples/wwdc-r1.json --absent 1-C --budget 10 --json
python test_panel.py
```

- 文本变更单将顾云调往南厅、苏越补入西厅，到场变更 2、重复执裁 1、升降任 0。待命者无法直接补南厅，原因是院校回避。WWDC 节选的 JSON 用独立解析器重开，1-C 单列缺席，10-C 与 Reserve 分别接 Room 1、Room 10，成本 (2,0,0)。争用同一主席的样本退出 3 并指出具体房间及裁判。12 项自带测试均通过。
- 新造 80 轮，固定种子 72082，每轮 7 名裁判、两间房，一房一主席两翼、另一房一主席。随机变化到场、资格、院校、队伍回避、单向裁判互斥和历史次数。经标准输入运行 CLI，另用 `itertools.permutations` 从到场人员枚举四席，丢弃非法表，直接按“原新席位不同人数、重复执裁次数、升降任人数”比较。62 轮有解、18 轮无解，状态全部吻合；62 张新表逐张核对合法、三项目标及通知人数，全部相符。
- 将首轮原双翼与裁判输入顺序反转，仍出同一张零变更表。预算 1 的跨室样本退出 4，状态 unknown、没有完整表。WWDC 样本预算 10 返回 5 和可用表，标注 feasible；恢复默认预算后证最优。未知 `--absent ZZ` 返回 2。

## 录入风险与验收

对一间包含院校 U 的房间，给原主席 `schools: ["UU"]`，程序正常返回并保留原主席。未参赛院校本可合法出现在裁判资料中，程序也无法判断用户的原意。README“无效引用会报错”容易让裁判长以为院校名有同等检查。应明确院校采用完全一致的自由文本，或提示未命中本轮任何队伍的院校。复验时，合法的非参赛学校可继续保存，拼写失配的影响能被操作者发现，确实登记 U 时该主席不能再执裁本房。现有解的正确性、无解及预算状态应保留。现场通知的实际送达与超出声明上限的赛事不在实测范围内。
