# P06 · 实际 Finale 文件的兼容性复核

主智能体 /root 未参加 P06 实现。对项目提交 02e79eae75d50e9683e0d69654f18bae025f3876 导出的干净快照，直接运行 python -B choir.py inspect FILE。来源是 [MakeMusic 的官方示例集](https://www.musicxml.com/music-in-musicxml/example-set/)。页面记载该组由 Finale v27 导出并按需要作手工调整。只保存来源信息、文件指纹和复验结果，源乐谱在原站可下载。

| 文件（同一 https://wpmedia.musicxml.com/wp-content/uploads/2021/06/ 目录） | SHA-256 | V1 观察 |
| --- | --- | --- |
| Dichterliebe01.musicxml | 602068e968e796d343e03eaf9de083af455dcdd6668837fc54f85457e47c1224 | 27 小节，声乐 lane 有 62 次起音 |
| BrahWiMeSample.musicxml | 515c23413d01554f96d66ee3f7d491bbd1d8a1d091c4281a18f04fb7845ba61a | 13 小节，声乐 lane 有 34 次起音 |
| FaurReveSample.musicxml | 05d20b22e88a951eb197be74fd0fb4f729b77fedc72a372c4a2b7ed69d7cd12e | 退出 2。P2 第 3 小节报 chord lacks a preceding pitched note in its lane |

Fauré 失败处是合法跨谱表和弦。同一 voice=1 的 A、C 写在 staff=2，随后 E、G 写在 staff=1，后 3 音都有 chord 标志。按谱表分别输出时仍应采用同一前导音起点。由 P06 负责人修正并写回归，实际来源文件由独立评审复验。
