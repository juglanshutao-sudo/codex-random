# 和弦注记员独立初审

评审任务路径为 /root/review_systems，未参与 P14 实现。冻结提交为 84b52be04e94afe9d528f8b5651a9b1a22c6724c。快照 /tmp/p14-review-6ayc5gfx/chord-notary--c345--p14，Linux、CPython 3.12.14。查阅 core.py、decoder.py、notary.py、evaluate.py、训练与留出数据及其来源说明。

**结果。** 已验证重训、留出命中、人工改签持久化及冲突保护。发现 train 成功写出、annotate 无法读取其模型的输入不一致，应修正。另有能够漏过复核筛选的真实和弦类型。

- `python3 -B verify.py`、`python3 -B evaluate.py` 均通过，3 首整句的逐格结果分别为局部 4/5、4/5、5/6，序列 5/5、4/5、5/6。night 第 3 格省略根音导致错判 C:maj，ink 第 5 格 B:dim 位于词表外仍猜 G:maj。训练与留出曲名不重合，语料为同一开发者原创设计。准确率仅适用于这 16 格。
- 另在临时目录独立调用 train，结果与 evidence/model.json 逐字节相同。annotate 写入第 6 格的三个 MIDI 为 47、53、62，各占拍数 1。两个子进程同时运行 `correct <doc> 6 B:dim|B:dim7 --expect G:maj --reason ...`，前者返回 0，后者退出 1 报现值 B:dim。第三个进程 show 读到 UTC、旧值、新值、原因，export 的当前值为 B:dim、修改数为 1；原始路径 G:maj 和局部 D:min 仍可回查。本次顺序只代表该次竞争的结果。
- 可复现缺陷在 core.py:24–32 与 notary.py 的 model_from。制作两行 TSV，第一行为正常表头，第二行令 piece=phrase、chord_sequence 为 C: 后接 U+200B 零宽空格再接 maj@60,64,67。train 成功并产生模型；立即用同一模型 annotate data/draft.json，退出 1，报“训练标签非法”。来自文档/网页复制的不可见字符可造成这种状态。建议复用同一个校验，在训练阶段给出曲名和标签位置；错误时保持目标不存在，并保留正常 Unicode 升降号标签的往返测试。
- 独立新写五格 G:maj、C:maj7、F:maj、静音、A:min。在第 2 格放 48、55、60、64、71，两个 C、一个 E、一个 G、一个 B。重训模型判为 C:maj，条件边缘概率 0.90725466，低频音级占比 0.2，没有复核标记；整首 `show --review` 只打印表头。在这次四个词表内格预测正确。这里说明 0.25 阈值很容易被八度重复音稀释，不能把筛选结果用作训练外和弦探测的保证。建议在示例加入无标记漏判，或设计复核提示后同时交代正常和弦产生的额外提示。此前 README 已提及这一风险。
- DCML 的真实语料将同一乐章的 notes TSV 与包含谱位的 harmonies TSV 对应；本项目的音符编号和改签履历对齐了部分工作流，尚未实例验证该语料的来回导入。mir_eval 对根音、质量、低音和时长给出不同指标，项目的等长格严格标签比较是较窄指标，不能推论到有转位的开放曲库。[ABC 使用指南](https://dcmlab.github.io/ABC/introduction) [mir_eval 和弦评测](https://mir-eval.readthedocs.io/latest/api/chord.html)
