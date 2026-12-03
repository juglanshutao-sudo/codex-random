# P15 V3 独立终验 · 五扇元音窗

20261202-cfd2505b6a / P15，review_language。冻结提交 `16a306c5efd348572ec35bee935b9c9457762452`，读本 SHA-256 为 `ad5c4b7ef7d10fabf598736f87d90f519c06eb0d5251b5c3af24e75254bed475`。Linux 6.18.64 x86_64、Poppler 26.05.0、PyMuPDF 1.26.6、Python 3.12.14。沿用 V1 首读笔记；本轮重新光栅化并阅读第 2–12 页，另以 MuPDF 查看第 6 页。

```sh
pdftoppm -f 2 -l 12 -scale-to 790 -png edition/five-windows.pdf /tmp/five-final
pdffonts edition/five-windows.pdf
python3 verify.py
python3 verify_report.py
```

**原五篇与制版。** Poppler 中的 “The map seller”、U 篇的 “Mud sucks hubs” 与 “Mum hugs mud” 都能连续识读，MuPDF 的 U 篇也有完整词界。五个字体资源（中文、西文正体/斜体、无衬线正体/粗体）的 emb 均为 yes。A 父亲拿回帽子、I 先抓破针织物再握手、E 和 O 的警报与开饭声，以及 U 中离合器/抓握的双义仍能读出。第 11 页现问 Jump 是司机催自己还是喊孩子，修正了 V1 把主语读死的问题，保留与末尾两句主宾倒换相称的空间。

**新增对读与尾声。** 第 7 页先听厨子叫人，再听守铃人拉绳、司机的闷响，最后留给孩子一句 “I miss its din”；第 8 页把孩子认错的触感、扯裂的袖口、皮肤与父亲的帽子接在一起，按页尾指示把 “Ah, Dad” 挪到前面读，口气确有变化。第 9 页让皮肤上的勒痕、靴上的两点滴痕和账页上三点水彼此呼应。每页各 5 个内部链接，我另取出其实际目的页与落点，第 7 页分别回到 5、3、5、6、4 页；核验器同时复查全部 15 个摘句的原文与落点。第 10 页是新的 5 个两行短节，孩子的 “I didn't knit it. / I will stitch it.” 从事发时的惊惧走到事后的补衣，U 的 “Dusk mustn't rush us” 回答了前面必须开车的催促。主篇与尾声两份校本分别包含 426、40 词，双扫描及 PDF 逐行核对通过。

**文件保全。** V1 原稿自覆盖用例、软链接、硬链接、目录别名及跨正文/尾声写入均被拒绝；模拟 fsync 和 replace 失败均保留旧报告。另复制整份 coda，将自选的别名硬链至其 a.txt，再让 audit.py 以该别名作报告，实际退出 1 并报 `report path refers to a manuscript`，原稿逐字节相同。正常外部输出与发布的逐词表一致。

终验通过。实测确认数字读本的字体、分行、书签、回读链接和输出保护；纸张、印厂套印与真人集体朗读未作现场验证。
