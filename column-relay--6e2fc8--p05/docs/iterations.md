# 实测与改动

## V0 · 跨版引用是否可回溯

- 类型为实质迭代，执行者为 /root/p05，环境为 Python 3.12.14 / Linux。
- 从公开的 1814-04-02 期报纸独立读取文件表、指针和两页 ALTO。若引用只能靠文件名或页面排序猜测，或无法命中原始块，则不能实现文章级追溯。
- 新建 `public_sample.py`，固定数据版本与文件摘要；直接从 `DIVL10` 统计五个目标区域，结果顺序为 P1_TB00005/6/7 和 P2_TB00001/2。发现数据使用 `file://./` 引用和无命名空间的 ALTO。
- 命令为 `python public_sample.py /tmp/p05-collation/18140402_1`。查看[五条逐块测量](../evidence/public-collation.json)。下一阶段需能选择任意标引文章并记录缺件。

## V1 · 整篇抽取与来源导出

- 类型为实质迭代。实现 CLI 列表和抽取，支持分层逻辑段、METS 文件表、顺序引用、ALTO 页面与区块索引、SHA-256、块框、行号、并存的完整和缺失区域、三个导出文件。运行时脚本 SHA-256 为 `58939584ad602417856f65336d6d0753b0c568d59fb7b82c105df2f398220da8`。
- 以独立编写的两页示例制造三个干扰项：同名区域 ID、顺序相反的 XML 节点、邻栏的另一篇文章。另用公开 1814 年期号验证五个区域的文件、顺序、框、340 行及 3,154 词元均与直接计数一致。源 XML 只下载到临时目录。
- 本项目目录中执行 `python -B -m unittest discover -s tests -v`，八项均通过，包含从命令行重新打开导出的文件、未知文章、损坏 XML、缺件、缺块、重复 ID、路径约束和 OCR 短横。公开对照执行 `python -B verify_public.py /tmp/p05-collation/18140402_1`。[导出实物](../evidence/ferry/article.json) · [公开对照结果](../evidence/public-check.json)
- V1 请独立评审用自己的输入复核；其后重点考察断词处理能否同时提供顺读文本与逐行证据。

## V2 · 修复图注前后直接指针错序

- 类型为实质迭代。主协调方独立执行批次 `reviews/practical_probe.py`，构造同一 ARTICLE 的直接 fptr、CAPTION 子分区、另一直接 fptr，记录问题 P05-ORDER。V1 输出 bell、lead、market-block，预期 bell、market-block、lead。影响是文字会移动到图片说明之前。
- 负责人 /root/p05 用新回归测试复现了错误。改为按树遍历顺序产生指针，每次只有同一逻辑所有者的连续指针才能共享输出段。中间遇到其他所有者即开启新段，继续正文沿用同一分区 ID。V2 的 relay.py SHA-256 为 `a405a93319f1126048abc68e29d25d6ef3b077b3aa299b9a6172422911e2424a`。
- 在 Linux、Python 3.12.14 从项目目录执行 `python -B -m unittest discover -s tests -v`。旧代码 9 项中该新用例失败；修复后 9 项均通过。独立复验由原评审在批次审查目录另行记录。

## V3 · 并列顺读稿与原始行证据

- 类型为实质迭代。ResegmentArticle 的顺读稿可处理断词。V2 只保存带来源的原始行。增加 `reading.txt` 和逐段拼接依据，使用 ALTO 的成对替换标记，不猜词。跨区域乃至跨页只能在同一逻辑段的相邻行拼接；缺块、空区、逻辑分段及不一致的替换值终止拼接。每次拼合记录两端页文件、区块、行、String ID，原来的逐行文本仍可核对。
- 负责人用同一真实法国报纸重新核验。独立扫描原文件中每相邻两行的末、首 String，直接对照所有词元 ID 和替换值，五段共发现 0、9、7、12、14 对，合计 42 对；340 行、3,154 个词元与 5 个区域的原始测量一致。历史 OCR 的替换值本身可能有错，读取者可回查具体行。
- 命令为 `python -B verify_public.py /tmp/p05-collation/18140402_1` 与 `python -B -m unittest discover -s tests -v`。13 项测试通过，覆盖跨文件同名区域中的拼合，缺标、矛盾标记、缺块和跨段的保守处理。V3 的 relay.py SHA-256 为 `5d80e90334fa565c0ad614a8637b6d0eaf73a89191e2fa5157ebe7d5894c3ec3`。[公开样本实测](../evidence/public-check.json) · [顺读示例](../evidence/ferry/reading.txt)
