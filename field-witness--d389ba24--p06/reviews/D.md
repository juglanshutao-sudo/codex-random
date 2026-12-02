# P06 独立评审 D

评审人 /root/review_d。被审提交 7cab5bafa39a0443af54bc96d6bd5c41075d803e。Linux x86_64，Python 3.12.14，FFmpeg / ffprobe 7.1.5。所有操作从固定版本导出目录进行，结果放在独立临时路径。

## 实测

```sh
python -B -m unittest -v
python demo.py demo-run
python witness.py report demo-run/report.json --review-only
sha256sum foreman.y4m
python witness.py scan foreman.y4m --window 2 -o foreman-local.json
cmp evidence/foreman.json foreman-local.json
python witness.py report foreman-local.json
```

两项测试全部通过。五个可重建视频共 300 帧；混合片四个一秒窗顺序为 TFF、TFF、BFF、BFF，四窗都是标记冲突。静止片两窗各 25 帧，均为 0 票。重开 JSON 导出的复核清单有六个数据行。

使用已下载的 Xiph Foreman 原始外部视频重新解码，输入 SHA-256 为 `9b37e95ae2d06b3b173d6130965f450009216084bae12b2025248814baf057af`。输出与已保存的外部样片报告逐字节一致。300 帧分成五个两秒窗，逐窗有效票数 7、20、36、50、4；中间两窗得到逐行判定，其余三窗保守送审。另以已有报告路径重新扫描，退出 2，原文件未变。有效视频后接损坏媒体，退出 2，未发布半份报告。

## 需求与实现

阅读 witness.py 的流选择、像素投票、PTS 分窗、显示场序映射、拒判和 CSV 逻辑。对照 README 的 EBU QC 0041B、FADGI、idet 和 QCTools 工作情境，按时段指出标记冲突与可用证据，能够供人工检查。结论受像素运动、纹理与窗口阈值影响；一条外部逐行样片只验证所列结果。

## V1 待修正

将 demo-run/top.y4m 和 bottom.y4m 分别复制为 box-a/reel.y4m、box-b/reel.y4m。运行下面两条命令。

```sh
python witness.py scan box-a/reel.y4m box-b/reel.y4m --window 2 -o two.json
python witness.py report two.json
```

产生 `reel.y4m,0,1960000,tt,tff,consistent,50,49,1.0` 和 `reel.y4m,0,1960000,bb,bff,consistent,50,49,1.0`。两卷有相同名称与时段，JSON 各自含哈希，CSV 的 source 只取最后一级文件名，且未输出哈希，移交清单无法唯一定位对应实物。建议提供在同批内可消歧且能定位到输入的标识，或明确拒绝存在重名的批次。V1 等待修正后独立复验。
