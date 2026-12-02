# P03 行预测编码 · 独立复现与反例

评审任务路径 `/root/review_reproduce`。未参与实现。提交 `d1f130cea1751b0107352161ba558cde0cabe5e5`，执行 `python /tmp/c345-review-snapshot.py d1f130c P03`，在 `/tmp/p03-review-ys5_wv3n/row-witness--c345--p03` 运行。CPython 3.12.14、zlib 1.3.2、Pillow 13.0.0。

`PYTHONDONTWRITEBYTECODE=1 python3 verify.py` 退出 0。重建 24 张图、216 次双路解码、5,000 个穷举评分及字节一致的 CLI 输出。逐图数据的 H1 为 7 个结构层，H2 为 2 个。一个层仅改善 1 字节，判断依赖当前 zlib 和样本。

**自造有限搜索反例。** 6×4 图的四行十六进制像素为 `031313000303 / 131313131313 / 061616030606 / 031303130313`。我另写五种邻居预测器，逐行连接真实标签与模 256 的残差，用 `itertools.product(range(5), repeat=4)` 加 `zlib.compress(...,6)` 穷举 625 种。最短 IDAT 为 26 字节，4 种并列，字典序首个为 1010。项目以预算 60 运行 `Trial(rows).search(60)`，16 次新试探后止于 1111、28 字节，Pillow 解码像素一致。说明样例中的八次最优证书不能推广为搜索保证，无损转码和已公布的八张证书没有受到反例推翻。

**需修正的输入问题。** README 声明接受单幅 8 位 P5。以 Python 写入 `b'P5\n1'+sep+b'1\n255\n\x7f'` 并运行 `python3 cli.py x.pgm o.png`，换行分隔成功并输出 67 字节 PNG，分隔符用 VT (0x0B) 或 FF (0x0C) 均退出 2。定位 `cli.py::read_pgm` 的字符类只列出空格、TAB、CR、LF。Netpbm 对 whitespace 明确包含 VT、FF。建议同时覆盖头部与 Maxval 后的单字节分隔符，维持不吞二进制首像素的行为。[PGM 规范](https://netpbm.sourceforge.net/doc/pgm.html)

**V1 结论：研究数据复现通过，通用 P5 输入有可复现的兼容性缺口。** 正式验收应以 VT、FF 两个最小输入复验修正。真实照片及其他后端的表现未在该实验验证。
