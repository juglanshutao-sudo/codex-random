# 设计依据

- Michael Collins 的 Inside–Outside 讲义把规则的观测计数写成给定句子的条件期望。项目对每个分割、每条具有独立 ID 的规则累积该事件的后验，并对同一 ID 的各出现位置求和。讲义使用闭区间，接口转换为 Python 半开区间，以便直接检查 tokens[i:j]。[The Inside-Outside Algorithm，第 2、3、4.1 节](https://www.cs.columbia.edu/~mcollins/io.pdf)
- Goodman 的 CKY 例子用同一套分割结构解释识别与内侧质量的计算。这里以逐层合并的图表求总质量，以逆向遍历传播外侧贡献。测试中的小树枚举独立遍历派生树，可以检查相同标签的两个子节点是否都收到了外侧贡献。[Semiring Parsing，第 1–2 页](https://aclanthology.org/J99-4004.pdf)
- SciPy 给出 logsumexp 的定义和数值稳定性说明。标准库实现采用两项形式 max(x,y) + log1p(exp(-abs(x-y)))，以负无穷表示零质量。无需安装数值计算包。[SciPy logsumexp](https://docs.scipy.org/doc/scipy/reference/generated/scipy.special.logsumexp.html)

## 工具参照与差距

NLTK 的 InsideChartParser 按部分树的内侧概率安排边的处理次序，可用 beam_size 控制搜索。本项目面向需要查阅“一个成分在全部解析中占多少”的学习者，遍历完整严格 CNF 图表，额外输出外侧质量、逐规则软计数与局部后验分解。[NLTK 概率图表解析器](https://www.nltk.org/api/nltk.parse.pchart.html)

Torch-Struct 的 SentCFG 把词、二元规则和根权重分成三个张量，并按跨度宽度做批处理。这里以带 ID 的规则列表为接口，以便把两个文本相同的产生式追溯到输入中的不同记录。项目运行时用标量图表，当前单句 CLI 的吞吐量没有与其张量批处理实现做对等测量。[Torch-Struct SentCFG](https://nlp.seas.harvard.edu/pytorch-struct/model.html#cfg)
