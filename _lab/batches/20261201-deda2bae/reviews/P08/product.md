# P08 歌单迁移独立评审

评审 task ID 为 /root/review_interaction，未参与实现。V1 提交 80a30c96339a04b9450b4370d83eb8a0c2c1ee07，目录 tree b477e381800164cb0c0ab878d8d1403e338ea30b。核对 README、真正的旧歌单、源码、研究文档和说明书 §8–10。Linux、Python 3.12.14。

在评审目录运行 `python cli_probe.py "$SRC"`，SRC 取 versions.tsv 的冻结路径，原始输出在 cli-output.txt。另在冻结源目录运行 `python -B examples/demo.py`，得到 PASS，涵盖 5 条歌单项、4 条本地 PCM、拒绝覆盖、候选变化和重开。

- **独立路径挑战**。新库 Live/Café.wav 使用 NFC，Studio/Café.wav 使用组合音标；旧歌单两次引用同一未知父目录的名字，中间插入 HTTP 流。scan 对两行均给出两个候选，未裁决的 export 退出 1 且无产物，选错名字退出 1。依次把第 2 行选为现场版、第 4 行选为录音室版，另存两次并 show 重开，选择仍独立。改名整个库目录后导出，输出为注释、现场版相对路径、原样流地址、录音室版相对路径，verify 返回 0、两条本地引用。再增加同名候选，用旧簿 export 正确失败。
- **HLS 与空歌单误报**。同一个有效远端分片 HLS 清单经 scan 返回 1、明确拒绝，经 verify 却返回 0 并打印「重开成功，本地引用 0 条」。仅含 #EXTM3U 的空清单也得到相同成功。resettle.py 的 check() 会跳过所有指令和空行；验证入口没有执行 analyze() 的 HLS 和零曲目检查。用户将非适用格式误判为合格迁移成品。由 P08 负责人把格式判断统一到两个入口，并保留合法纯 HTTP 曲目表的支持。V1 待修。
- **迁移簿不完整可无声通过**。仅有 format 和空 rows 的 JSON，show 退出 0 且无任何输出。read_plan() 只判断版本字段，show() 看不到丢失的字段。负责人应验证必需字段、类型及行号/选择关系，在不能重开时明确失败。V1 待修。

相对路径基准与 beets 的搬库工作流吻合，MediaMonkey 的人工裁决环节在此可重复保存，RFC 8089 常见 file URI 在演示中按预期解码。没有移动事件数据库、音频内容鉴定或全历史 URI 兼容承诺。正常恢复、搬库、导出得到支持；验收入口对错误输入的可信度需复验。
