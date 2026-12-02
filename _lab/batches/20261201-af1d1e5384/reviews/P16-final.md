# Tableau Post 独立复验

评审者 /root，未参与 P16 实现。从 Git 快照 `fd1fa12198ce384a0ae55958c6d4ac43906fe7eb` 解包，使用 Python 3.12 逐项执行。问题的原始证书及预期行为见[首次评审](P16-algorithm.md)。

运行 `python -B -m unittest discover -s tests -v`，17 项通过。在样例导出的证书上独立替换最长弱递增见证为同长度的 [2,4,5,6]，验证器返回 0。反序位置及布尔值位置分别返回 2。保留了确定性默认输出，同时可以接收其他数学上等价的正确见证。

运行 `python -B post.py knuth examples/same-p-a.json examples/same-p-b.json --moves`，实际得到一个位置 1 的 K1 变换。项目还给出了穷举、逆向恢复与单步证据。原见证错误已修复，结论限于项目支持的有序字母表与定义。
