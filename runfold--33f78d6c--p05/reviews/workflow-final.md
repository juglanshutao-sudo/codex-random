# P05 Runfold V3 独立终审

审查人 `/root/workflow_review`，未参与实现。以 `git archive a188229d4af770a1329812ee1674c1b56832888d` 导出项目，在 Linux、Python 3.12.14 和 ffprobe 下运行。**通过。W05-1 已关闭。**

重建初审的 48 kHz、24 位双声道试件，保留 36 字节调音用 smpl 头，循环数为 0。执行 `inspect → export → diff → apply → inspect`，ID 7 从第 3 帧移到第 4 帧，派生品 SHA-256 为 `e5c372dd62553ca17ce51278efa54aa17c2f3b4ae229056627df2e805f92b922`。原件未改；派生品内 smpl 头和 PCM 与原件逐字节一致。另建 1 个真实采样循环的文件，移动被拒绝、无输出文件，同位置修改标签成功，循环数据仍相同。

接收方给派生品改名，用原回执运行 `python runfold.py verify copy-other-name.wav receipt.json --source pitch-only.wav`，三项结果依次为 `whole_file, audio, source`。无原件可核对前两项。独立改变头部调音参数、PCM 字节、指定错误母带时分别得到 `whole-file SHA-256 differs; audio matches`、`audio SHA-256 differs from receipt`、`source SHA-256 differs from receipt`，均退出 2。

四份 FADGI 测试附件再次完成零改动逐字节往返。含标准 cue 的两份经修改后，ffprobe 读到新标签。Windows-1252 欧元符、空标签、首末帧、0 及无符号最大 ID 保留。已有目标和越界帧均受保护。公开 14 项回归测试全部通过。核验预设回执来源可信，未验证数字签名或私有场记格式的语义。

复验命令为 `python -B /tmp/33f-workflow-final/check05.py`。原始输出为同目录 out05.txt、suite05.txt。
