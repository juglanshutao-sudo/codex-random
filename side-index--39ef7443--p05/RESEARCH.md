# 需求与参照

## 现场记录与本项目推断

观察：Latah County 口述史的实施报告记载约 570 小时录音。学生从纸本摘要录入标题与梗概，并依据换面调整表手工把时间改为连续录音上的位置。这是一个具体迁移流程的记录。[Becker 与 Passehl-Stoddart，Code4Lib Journal](https://journal.code4lib.org/articles/10643)

推断：如果卡片的面号缺失，但条目顺序和基于保留音频的面内经过时长可靠，前后的明确面号与时刻回绕有时足以恢复位置。未唯一定位的条目应由编目员回听、检查原卡和转录日志，再补证重算。本文样例由作者构造，未使用馆藏原音频或被访者资料；现有证据未验证实际馆藏上的恢复率。

## 查阅过的三项参照与取舍

|参照|该系统或流程的具体能力|本项目采用的部分与差距|
|---|---|---|
|[Latah County 实施报告](https://journal.code4lib.org/articles/10643)|登记面内时间、标题和梗概；用调时表手工修正访问录音的时间。|保留转录字段和来源，在条件成立时计算全部可行面号。人工录入中的错字与介质丢失仍需回查。|
|[Aviary，OHMS Indexing Module](https://coda.aviaryplatform.com/5-indexing-module-124)|管理访谈段落与标题、双语索引以及受控词字段。|保留原题、原摘要、稳定行 ID；当前只交接时间复核 CSV。没有实现、测试双语字段模型或 OHMS 导入。|
|[Omeka S，OHMS Embed](https://omeka.org/s/docs/user-manual/modules/ohmsembed/)|发布时关联媒体与从 OHMS 导出的 XML。|每套结果绑定访问录音标识与源文件指纹，留下导入前复核依据。工具不发布录音，也不生成 OHMS XML。|

机制上的相邻工作是按已知切点平移提示。本任务在换面位置未知时用全局顺序恢复面号，一个可行的完整轨迹只证明某种解释存在。

## 校准样本的来源

美国国会图书馆 American Folklife Center 的 Don Yoder 馆藏目录第 35 页，1976-04-11 的 RYJ 4339 记一盒录音带，A 面 00:30:23、B 面 00:17:40。[馆藏目录，第 35 页](https://findingaids.loc.gov/exist_collections/ead3pdf/afc/2013/af013004.pdf#page=35)

[时长清单](examples/loc-ryj4339.json)只移录两个目录时长。15 张[测试卡](examples/loc-synthetic-cards.csv)全部合成，卡片 ID、读数、面号和拼接方式均为实验设定；目录时长没有经过访问音频测量，样本不描述这场实际访谈的段落或内容。
