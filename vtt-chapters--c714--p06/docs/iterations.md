# 迭代记录

## V0 · 异采样率与边界

先验证章标落在音频接缝时，前一文件的尾端和下一文件的起点只产生一次切换。实现了有理数累计时钟、按文件帧率取最近帧、半开区间求交。运行 `PYTHONPATH=. python3 tests/spike.py`。三个轨道的手算期望为 3、2、6 帧，闭合总长为 11/3 秒，实际输出一致。[原始输出](../evidence/v0.txt)

这一阶段只验证内存中的坐标，尚需验证序列化时钟以及实际 WAV 裁切。

## V1 · 制作、发行目录和回读

加入 WAV 实读、样音、SMIL 生成、逐段账本、章节跳转表和独立的顺序游标校验。校验先按源清单打开 WAV，再从 SMIL 重建播放路径并核对两张表。编译在同文件系统的暂存目录里完成校验，再一次发布。

运行 `python3 chapterbook.py compile demo/book.json demo/edition`，在新进程里执行 `python3 chapterbook.py verify demo/book.json demo/edition`。共三章、四卷、五片段，时长 16213/1600 秒。FFprobe 实读帧数依次为 52999、46926、23463、38742，合计 162130。[原始读数](../evidence/v1-cli.txt)

运行 `python3 -m unittest discover -s tests -v`。七项通过，含不同采样率下实际读取 PCM 值的逐章核对、时间取整、拒绝破损 WAV、拒绝对 SMIL、账本、导航和媒体的修改。[原始测试结果](../evidence/v1-tests.txt)

待独立审查。实际 DAISY 阅读器依赖完整成书的 NCC，此实现的测试限于出版中间件。

## V3 · 对接 Audacity 标签导出

V1 要求在 JSON 中逐一录入起点。依据 Audacity 手册的标准标签格式，新增 UTF-8/BOM 标签文件入口，支持点标签和贯穿完整章节的区域标签，保留已有 JSON 清单接口。额外检查区段结束位置，能够指出意外的空档、重叠、错行、缺失标题或频谱扩展行。末区段对齐允许六位小数导出时对书尾的舍入。

从真实 WAV 与 [Audacity 格式样例](../demo/labels.txt) 编译，然后以另一份独立的 JSON 章标打开产物。命令为 `python3 chapterbook.py compile demo/book-labels.json from-labels` 和 `python3 chapterbook.py verify demo/book.json from-labels`。两条入口产出的七个文件逐字节相同；[文件哈希](../evidence/v3-compare.txt)记录本次对照。CLI 回归新增 UTF-8 BOM、CRLF、边界取整、重复输入源与五种坏行的断言，共十项通过。[输出](../evidence/v3-tests.txt)

频谱频率字段不参与导航。工具会提示使用标准标签导出。独立评审与问题复验由另行指派的评审者负责。

## V2 · Independent review correction

The independent reviewer relocated every relative media URI by setting xml:base on the exported document. Verification previously followed the original directory and reported success. The verifier now rejects a changed base URI anywhere in its supported SMIL profile; a regression also exercises a nested body element.

## V2 · 独立审查结案

完整记录见 [独立审查](independent-review/README.md)。本项目受审源码提交为 `01a90097f82fe6f1405c98de6826d7439b270058`。各份评审列有自己实际检查的版本、附加输入、观察与问题处理。
