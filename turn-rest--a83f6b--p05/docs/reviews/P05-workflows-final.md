# P05 Turn Rest · 最终独立复验

**通过。** 复核人 workflows。从 `ad6a9ebb64bed04ecdeae14ad0c33abf55ee7e34` 单独归档项目，使用 Linux、Python 3.12.14 运行。此前记录的释放时间误判已经消除。

| 实际执行 | 独立预期及结果 |
|---|---|
| 原两小节样本，JSON 重开 | 四分音符 60 BPM、divisions=2。无偏移为 1+2 秒、WINDOW；仅给最后发声音符加 release="2"，实得 0+2 秒、SHORT。改用左页开头无翻页。越出小节起点的 backup 在第 18 小节返回 2。 |
| 自制三小节和弦样本，--explain --compare | 初版分页前同时终止的 A4、F4 均列作前音，小节 X、遍次 1、声部 1、谱表 1 均正确；翻后首音 B3 属小节 Y、遍次 2、声部 2、谱表 2。3+1 秒恰好够四秒。把分页后移一小节，遍次 2 移除 WINDOW，遍次 3 新增 SHORT，问题数由 0 变 1。 |
| 输入变化 | 在修订版把 60 BPM 改为 90，比较返回 2 并提示音乐内容不同。在原版把 B3 起音提前两 divisions，四秒门限的 --windows-only 返回空清单。 |
| 项目测试 | python -B -m unittest -q 实测 19 项通过。 |

独立驱动命令为 `python -B /tmp/workflows-final-05/check.py` 及 `python -B /tmp/workflows-final-05/v3.py`。核心入口为 `python -B turnrest.py old.xml --format json --minimum 4 --explain --compare new.xml`。结论覆盖可读取乐谱中的起止时刻、翻页判定和改版对齐。现场演奏、实际装订与个别演奏者的翻页速度仍待现场测量。
