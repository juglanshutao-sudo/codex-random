# 迭代记录

## V0 · 异采样率与边界

先验证章标落在音频接缝时，前一文件的尾端和下一文件的起点只产生一次切换。实现了有理数累计时钟、按文件帧率取最近帧、半开区间求交。运行 `PYTHONPATH=. python3 tests/spike.py`。三个轨道的手算期望为 3、2、6 帧，闭合总长为 11/3 秒，实际输出一致。[原始输出](../evidence/v0.txt)

这一阶段只验证内存中的坐标，尚需验证序列化时钟以及实际 WAV 裁切。

## V1 · 制作、发行目录和回读

加入 WAV 实读、样音、SMIL 生成、逐段账本、章节跳转表和独立的顺序游标校验。校验先按源清单打开 WAV，再从 SMIL 重建播放路径并核对两张表。编译在同文件系统的暂存目录里完成校验，再一次发布。

运行 `python3 chapterbook.py compile demo/book.json demo/edition`，在新进程里执行 `python3 chapterbook.py verify demo/book.json demo/edition`。共三章、四卷、五片段，时长 16213/1600 秒。FFprobe 实读帧数依次为 52999、46926、23463、38742，合计 162130。[原始读数](../evidence/v1-cli.txt)

运行 `python3 -m unittest discover -s tests -v`。七项通过，含不同采样率下实际读取 PCM 值的逐章核对、时间取整、拒绝破损 WAV、拒绝对 SMIL、账本、导航和媒体的修改。[原始测试结果](../evidence/v1-tests.txt)

待独立审查。实际 DAISY 阅读器依赖完整成书的 NCC，此实现的测试限于出版中间件。
