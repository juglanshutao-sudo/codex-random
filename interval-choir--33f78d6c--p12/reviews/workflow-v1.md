# P12 Interval Choir 独立工作流审查

审查人 `/root/workflow_review`，未参与实现。以 git archive 导出冻结提交 `009d1f232bc52e0f98e06d2cab02e114fcb45630`，使用 Linux、Python 3.12.14、系统 IANA 时区数据库。结论为本次实用工作流验收通过。

## 独立排练

四名团员，门槛两人、至少 30 分钟。Maya 在 Kathmandu 连交两条相邻记录（11:45–12:15、12:15–12:45）。Otto 在 Eucla 提交 14:45–15:15，Léa 在 Chatham 提交 20:15–20:45，Later 在 UTC 提交 08:00–08:20。其余记录在 2026-12-01。先换算为 UTC，可得前三人的交接窗口在 06:00–07:00，07:00–08:00 无人在场。

```sh
python choir.py schedule.json --format json -o report.json
python choir.py schedule.json
python choir.py skipped.json -o report.json
```

以 Chatham 时区重开 JSON。前一组 Maya、Otto 的实际排练窗口为 19:45–20:15，后一组 Léa、Maya 为 20:15–20:45，输出偏移均为 +13:45。允许换人的窗口为 3,600 秒，两组全程固定名单各为 1,800 秒；中间一小时无人空档正确。文本模式给出了相同名单。已有报表可成功被替换。当输入为 2011-12-30 在 Pacific/Apia 的 09:00（当地跳过了一整天），退出 2，准确指向 `availability[0].start`，上次成功报表散列不变。若输出是输入文件的另一硬链接，命令返回 2 并保全输入。空排班返回空名单与窗口。

随附纽约回拨示例复得两个 4,500 秒固定窗口和一个 9,000 秒轮换窗口。项目七项原测通过，其中包括 300 组独立穷举算例。工具覆盖排练组织者了解同组全程出席与分班轮换的需求，投票发起、邀请和成员通知仍由组织者负责。本轮验证了算法、实际报表读回和错误保护，尚无真实合唱团采纳或大团压力测量。[排期投票工作流](https://help.doodle.com/en/articles/9457279-how-do-i-participate-in-a-group-poll) · [PEP 495](https://peps.python.org/pep-0495/)

本轮没有待关闭的工作流缺陷。复验命令为 `python -B /tmp/33f-workflow-probe/check12.py`，脚本构造上述日程，实测结果在同目录 out12.txt。
