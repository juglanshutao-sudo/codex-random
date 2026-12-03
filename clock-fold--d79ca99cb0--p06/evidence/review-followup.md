# Lord Howe 半小时回拨复验

独立评审者 `/root/visual_first` 在冻结提交 `eeb16b96b50ea8a6b18db794d6251d3d1054754d` 检查了 Lord Howe 交接班的原始记录。主程序的整文件回拨策略可以揭示问题，却无法表达已核实的两个不同选择。下表前三行在 V1 命令行实测，末行为逐端点修复后的实际输出。[独立评审重现用输入](../examples/lord-howe.org)

| 解释 | worked | logged | exclusive | contested | excess |
| --- | ---: | ---: | ---: | ---: | ---: |
| V1 默认，跳过两条歧义记录 | 150 | 150 | 150 | 0 | 0 |
| V1 全部 earlier | 150 | 240 | 100 | 50 | 90 |
| V1 全部 later | 150 | 180 | 130 | 20 | 30 |
| V2/V3 第 4 行起点 earlier，第 6 行起点 later | 150 | 210 | 100 | 50 | 60 |

## V2 修复

原负责人按独立评审意见，把每条重复端点的选择、行号、标题及 CLOCK 原文保存在 JSON，并将选择绑定到源文本摘要和时区。重新读取后，第 4 行与第 6 行保留各自的起点解释，第 8 行仍报告不存在的当地时间。三段重叠为 35 分钟（2、4 行）、10 分钟（2、4、6 行）、5 分钟（2、4 行）。这一版源码 SHA-256 为 `423bdce5aa26f4d2f83e1591f70c3a43fab0a77f29fdc836a0e8ca07c9d60d7f`，11 项黑箱用例通过。

## V3 候选时长解释

V2 的表格只有空的选择栏与原文，交接人需要自行演算半小时偏移。V3 对每对端点枚举所有正时长的组合，并把 UTC 偏移、秒数和时长注记匹配情况写入表内。第 4 行现可直接比较 50 与 20 分钟，第 6 行可比较 40 与 10 分钟。两个端点都在回拨区时，即使两个组合时长相同，也保留两种不同的实际时刻。重放会比对记录及候选解释，避免沿用已更改的偏移依据。[已核实的审定表](../examples/lord-howe.choices.json)

```sh
python3 clock_fold.py examples/lord-howe.org --tz Australia/Lord_Howe --format choices
python3 clock_fold.py examples/lord-howe.org --tz Australia/Lord_Howe --choices examples/lord-howe.choices.json
python3 -B -m unittest discover -s tests -v
python3 evidence/replay.py
```

在 Linux、Python 3.12.14 下，13 项黑箱用例通过。测试包括人工确认与未确认并存、不同端点选择、输入替换或插行、时区错误、审定对象错位、候选时长被改写，以及所有 V1 边界实例。重开演示会按原参数逐字节复算两个场景的报告。[黑箱用例](../tests/test_choices.py) · [最终报告](../examples/lord-howe.audit.json)
