# 实验及阶段记录

## V0 · 闭区间与互斥候选

风险是边界遗漏或把条件候选并成确定叠层。先实现按区域边界切片，再合并相邻同签名矩形。区间包含末端。确定和待定的区域身份分别进入签名。固定种子 219，40 张图各有 20 个随机矩形，在截取的键区 4–28 和力度 3–26 上，对照独立逐点枚举的 24,000 个结果，同时检验矩形不重复。实际运行通过。[原始输出](evidence/v0-oracle.txt) · [逐点预言机](tests/test_coverage.py)

## V1 · 采样作者工作流

新增 SFZ 解析、分层继承、条件求值、audit 和 probe 两种入口以及文本、JSON、CSV 三种输出。引入带自然语言行注的双八度原创乐器，用一个刻意遗漏的强奏音、五键泛音层与可选择的轮奏/踏板组合检验解释和排错能力。完整覆盖域计数 56+1328+140+1524=3048。Linux x86_64 / Python 3.12.14 实跑 9 个测试，含缺失、非法、上界、继承清空、未知操作码、条件互斥、可重播模拟和原始错误流。独立审查由实验室协调方安排，V1 时尚未发生。

- `python -B -m unittest discover -s tests -v` — [输出](evidence/v1-tests.txt)
- `python -B keybed.py audit examples/forge-bells.sfz --keys C4..B5` — [文本](evidence/v1-audit.txt) · [同输入 CSV](evidence/v1-map.csv)
- `python -B keybed.py probe examples/forge-bells.sfz F4 100 --format json` — [JSON 及逐字段行号](evidence/v1-layer.json)
- `python -B keybed.py probe examples/forge-bells.sfz C5 82 --strike 2 --cc 64=127` — [实际条件查询](evidence/v1-pedal.txt)

对标差距中，模块化乐器使用的 include/define 和无法确定的条件范围值得继续处理。验证侧重静态映射，不声称跨引擎播放一致或验证了真实音频。

## V2 力度曲线

独立评审的四层鼓映射在 V1 产生 95 个条件点、32 个确定点。将 0 到 127 的索引式力度增益曲线纳入播放字段后，四层边界原样保留，127 个力度各有一个确定区域。非法索引与未识别的触发条件仍列为待定。曲线在区域参数来源中可回查。[输入](examples/four-layers.sfz) · [复测](evidence/v2-gain.txt)

## V3 分文件音色

Salamander 的多文件组织在 V1 无法打开。实现带来源的嵌套 include，保留在不同文件间传递的全局、分组和区域状态。对原创分文件音色实测 63、64 两侧的音色和每项参数来源，并以循环路径和缺失文件测试错误诊断。支持引号内的相对路径；宏和其他预处理仍需调用者先展开。[示例入口](examples/modular/bells.sfz) · [演奏查询](evidence/v3-include.txt)
