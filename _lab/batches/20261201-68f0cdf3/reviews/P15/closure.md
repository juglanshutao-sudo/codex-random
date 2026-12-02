# P15 独立复验

任务 /root 未参与实现。受审终版 `1b2b56ce7f16de72595e6c7d42c4ad3adc2af050`。在 Git 归档执行 `python3 -B -m unittest -q`，15 项通过。依 V1 记录从原句重建五种输入，将每个文件交给 `python3 -B cli.py inspect FILE --json`。80 个 FF 和五句 CP1251 拼三句 KOI8-R 均返回 review；首尾各五句 CP1251、中央仅一句 KOI8-R 同样返回 review。ASCII “report - 2026” 返回 equivalent，两句纯 CP1251 返回 decided。取混合样本的 [175,210)，用 `cli.py export FILE --bytes 175 210 --encoding koi8-r --output FILE.txt` 转出 UTF-8，复核与 35 字符原句逐字相同。

V1 两个反例均已关闭。项目表明检出能力随异编码区段长度而变，342 个构造挑战仍误受理 72 个，译文恢复保留人工复核。660 条独立源留出属于单编码样本，不用于估计混合语料的误判率。
