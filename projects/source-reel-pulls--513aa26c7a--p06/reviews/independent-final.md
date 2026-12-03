# P06 源卷抽条簿 · 独立终审通过

批次 20261202-513aa26c7a；审查人 /root/practical；冻结提交 `681795f9e58c2b7cd44c601f3e2ea45cee82dbf9`。从提交导出运行。环境为 Linux x86_64、Python 3.12.14，新增探针使用 Pillow 13.0.0 制作灰蓝、赭红两卷带帧号的 RGB 画面。核对 pull.py 的效果回溯、记录轨重叠检测，handoff.py 的四文件摘要与状态，输出表和入口说明。

首轮两个误判均已复验关闭。静帧注释令相应事件从回剪表移除，退出从 0 翻转为 1。两条剪辑相交两记录帧时返回 1，分别给出两条冲突诊断。合法 DF 原样例继续只拉 14 帧、省 8 帧。原有九项测试通过。作者重演能从跨桌的 3 段灰度素材恢复五条事件共 42 个记录帧。

独立另造 24fps EDL，两卷各有 24 个不同的真实 RGB 测试帧，包含同码不同卷、交叠复用、相邻记录事件和记录空隙。按导出在发送端提取 2 段 14 帧，发送五个报告文件和抽条后删除整个发送端目录，再在接收端检查摘要并重开 CSV。恢复的记录帧为 0–5、12–15，10 帧与独立期望逐字节相同，合并 SHA-256 为 89c84a88cea2707b0b4f90becf325b1c1db7e8c4b28d21395e26b3d022ea1131。抽查导出的接收端接触表，蓝色 A08–A11 后接红色 B08–B09，空隙后续接蓝色 A10–A13。删除接收端 pulls.csv，交接检查退出 2。

单视频轨直切、已知卷库存与完整报告的离线编单和回剪坐标通过。摘要核对限于报告传输完整性。本次使用原创测试画面，未在 Avid、Premiere、物理磁带机或实拍片场实测。

复验命令（项目根）：

```sh
python3 -B reviews/probe-practical.py
python3 -B verify.py
python3 -B evidence/replay_handoff.py
python3 -B reviews/probe-final-practical.py /tmp/recut-contact.png
```

[首轮反例和作者重跑](baseline-final-practical.txt) · [收发探针](probe-final-practical.py) · [实际输出](probe-final-practical.txt) · [按记录位置实际重建的帧](reconstructed-final.png)
