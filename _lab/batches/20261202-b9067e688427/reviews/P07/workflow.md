# P07 独立工作流评审 · V1 需修订

冻结提交 bc898a02397504725edfb250c4d0876a0bd3454b，批次 20261202-b9067e688427。先盲看桌面和手机，比分、八袋原位及 7−5=2 能当场判读，历史入口在手机当前回合之后。它们没有展示改判后如何追到原判。[盲看记录](blind-workflow.txt)

**高优先级：改判把旧八袋凭据覆盖，之后看不到哪一袋改变。** 导入五轮比赛示例，总分 12∶6，第六轮双方各三袋待续。打开第一回合，把 A 第 1 袋由洞内改为无分。刷新能接续改判。预览仅列整场 12∶6 → 9∶6，两栏都显示下一轮 A 开投。事实上第二回合因第一轮从 A 得分变成平局，开投从 A 改为 B，第三回合也受第二轮平局影响。提交后回看第一回合，仅余修改后的 4∶4；备份中该回合只有两队新袋位和 edits=1，关闭页面后用该备份无法还原原判 7∶4。V2 应保留逐袋改前改后及受影响的后续开投、终局信息，供复核与备份。V3 应用连续两次改判、旧版备份和恢复的改判草稿核查出处，并确保原始封存顺序不丢失。[改判前备份](workflow-evidence/before-correction.json) · [改判后备份](workflow-evidence/after-correction.json) · [回看的凭据](workflow-evidence/amended-receipt.png)

**现场流程与外部对照。** 用 ACA 公开的 5 对 2 及 4 对 4 比分，手动录八袋并封存。第一轮 A 加 3，第二轮均无净分，下一轮仍 A 开投。原始袋位由评审构造，未使用现场赛事数据。袋数不足时不能封存。正常待记六袋和正在改判的状态都能刷新恢复。错误备份被拒绝，正确备份恢复纠正后的 9∶6 和下一开投队。ACO §3.5 要求在计分确定以前保留袋位并允许赛场裁判解决争议；这里的修订历史建议旨在帮助赛后解释，不能据此宣称协会要求电子审计。[操作日志](workflow-evidence/run.txt) · [ACA 判分例](https://www.playcornhole.org/pages/rules) · [ACO 规则](https://americancornhole.com/rules/)

复验命令为 `python workflow-evidence/webcheck.py /path/to/board-cancel /tmp/p07-v1-review`，需 Python、Playwright、/usr/bin/chromium 和本机回环。V1 脚本会检查原始备份是否丢失逐袋修订轨迹。
