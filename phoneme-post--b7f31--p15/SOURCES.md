# 来源与方法对照

2026-12-01 实际阅读以下公开文档。直接工作流证据来自作者文档；这里未安装对方软件，也未做跨工具速度或精度排名。

| 参照与位置 | 直接观察 | 采用的检验与差距 |
|---|---|---|
| [CMUdict README 与固定版本](https://github.com/cmusphinx/cmudict/tree/74790861f652b15e4ac49015a90074ad62a27690) | 作者说明用途为英语语音技术，明确提示仍有错误、缺项与不一致。实际下载并解析 cmudict.dict，包括有编号的同词多读。 | 隔离全部拼写变体，保留多个参考与版权文本。本样本仅 1,900 个拼写，去除了重音，不能代替完整词典。 |
| [Sequitur G2P README，Using](https://github.com/sequitur-g2p/sequitur-g2p/blob/master/README#using) | 文档实际给出训练字典、互斥测试字典、训练模型、逐级 ramp-up、--test 和 --apply 流程，指出最初的 unigram 较弱。 | 本 CLI 能更换配对词表、持久化权重并拒绝评估交集。本文模型只使用独立片段分布，未实现高阶联合序列语言模型。 |
| [Phonetisaurus README，example](https://github.com/AdolfVonKleist/Phonetisaurus/blob/master/README.md) | 作者展示从 CMUdict 清洗、对齐、联合 n-gram、转换 WFST 到 n-best 的实际命令。2017-07-09 运行日志给出多个候选，2017-07-30 示例用概率质量阈值输出。Python API 能抽取 multigram 分数、对齐和整张图。 | 本项目能输出显式最优对齐、片段分布和全部未展示概率，利用可穷举小词格校验。未导出 WFST，候选发现受 beam 限制，未测试大词典吞吐。 |

实现独立编写，只复制了 CMUdict 派生数据和其原始许可。代码依 [MIT](LICENSE) 许可发布。训练/评估词表、样例内引用的词典发音和训练权重保留 [CMUdict 许可](data/LICENSE-CMUdict.txt) 与来源署名。

## 语料重建

原始 [cmudict.dict 文件](https://raw.githubusercontent.com/cmusphinx/cmudict/74790861f652b15e4ac49015a90074ad62a27690/cmudict.dict) 的 SHA-256 为 `81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22`。下载该文件后执行 `python prepare.py cmudict.dict extracted`，脚本核对 SHA、去重、分组和哈希排序。输入保留 3–12 字母的词，去除音素重音编号及词尾变体编号。样本不按模型结果挑选。实际输出 SHA-256 为：

- train.tsv　`365f68b337686ef4312f00ecf5321da3d02dc997b15b84b18c003b8fe0974d39`
- heldout.tsv　`2a7e9ab9053258efca577dc09875b0064557ddff2a7354e2c2f9dd0f3f337924`

完整运行使用 Python 标准库、shell、公开 GitHub 文件与 CMUdict 数据，无模型 API、运行时网络或 GPU 依赖。
