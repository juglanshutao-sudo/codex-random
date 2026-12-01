# Finiteglass 独立验收

评审 /root/p04，2026-12-01，Linux CPython 3.12.14。实际从 4cbc8bc35f82e0fae3d3089971a09904da0c280e 导出目录到 /tmp/fe49-p16-04review，在该副本运行。无 P16 开发、修订参与。

- python3 -B -m unittest discover -s tests -v 通过 4 组，覆盖作者的 324 台部分机和 52,650 种配对。另用独立字典解释器按词长、并集字母表 Unicode 顺序逐词枚举，确认严格/回归 JSON 数字例首次差异为 ["0","0"]。CLI 双路径分别为 start→zero→null 与 start→zero→integer。minimize 输出全量报告保存后重新打开，compare 返回 0、equivalent=true，unreachable 只有 retired。
- 独立新造非等字母表部分机。两侧均从 s 经 g 到 p，只有右侧接收 p 经 right 到 f，两边字母表分别为 g,left 和 g,right。CLI compare 返回 1，最短词 ["g","right"]，左路径进入隐式陷阱，右路径接受，examined_pairs=4。读取原实现的 BFS 队列、去重前驱、反序重建与终点接受性判定符合最短词和词典序约定。构造重复 JSON 键、未知目标、混类型词三个输入，均返回 2、诊断明确。
- **V2 修正建议，负责人 P16。** read_machine 见到任意顶层 machine 就忽略所有同级字段，会静默选择歧义输入中的错误识别器。独立反例 /tmp/fe49-p16-04review/ambiguous.json 同时声明顶层单一接受起点 s 和嵌套的同形拒绝机；run ... '[]' 返回 0、accepted=false。按严格 schema 原机应拒绝多出的字段，否则验证/安全审计时易误读。只接受无歧义原机或明确最小化封装（至少拒绝与原机核心字段混排），保留自己导出的完整报告可读回；用同一 CLI 输入复验歧义时 stderr 与 exit 2。
- 有效、无歧义的核心流程与最短反例已验证。深链的全表细化代价在 V1 记录中如实披露，未在此轮测吞吐。核查脚本 /tmp/fe49-p16-04review/check.py。
