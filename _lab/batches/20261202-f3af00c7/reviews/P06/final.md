# P06 独立终验

评审 /root，未参与实现。审查 Git 源树 9b716985a86255990cdd8065d4ce638e9fca5580。重新导出该提交，在干净目录使用原 LG-01 反例运行 galley.py，三个原生输入行现在同属于保留字面排印命令的 2–4 范围。LG-02 的原 13 行试样按 Amplifier、Relay、Signal、Tape 输出，与系统 MakeIndex 的印版次序相同，范围锚点和样式均保留。两项关闭。

运行 python -B -m unittest discover -s tests -q，11 项通过；另运行 python -B evidence/v3/differential.py，26 次与本机无样式 MakeIndex 实际执行所得范围、来源行和顺序均一致。在 README 声明的默认样式输入范围内独立复验通过。
