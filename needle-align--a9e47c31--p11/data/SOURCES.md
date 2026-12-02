# 英法样本与重建

训练、开发和留出测试的文本取自 eBible.org 发布的两个公有领域译本。我们下载并读取了原始 verse-per-line ZIP 的 TXT 文件和版权说明页。英文摘自 World English Bible Protestant Edition，法文摘自 Louis Segond 1910。包中保存派生的研究用分段摘录，原文可按每条 ref 回到书、章、节核对。[英文来源与版权](https://ebible.org/find/details.php?id=engwebp) · [法文来源与版权](https://ebible.org/find/details.php?id=fraLSG)

| 归档 | SHA-256 |
|---|---|
| engwebp_vpl.zip | 8970a1482027f9417305ed3a4ff5166548fb36ad2dcdad29c041de294c3ac506 |
| fraLSG_vpl.zip | fcdeac5aa1ebf857835a41bfa11f8fe5685c31ea602418a2998d4c870488f54b |

每部书取第一章第 1 至 16 节。每节的对应性来自发布方的节号。在每一侧寻找首个句末标点切为至多两段。两侧均可切分时保持原节，避免推测节内句子对应关系。句子以外的剩余部分可以是多句或跨节短语。分段规则借用两侧标点信息构造评测输入，拟合器和两种对齐基线只看到相同的无编号分段文本。测量目标是按原节重组这些分段。真正任意切分、整章缺失或在另一领域的表现有待另行测量。

| 用途 | 书 | 金标链接 |
|---|---|---:|
| train | GEN, EXO, RUT, JON, JOS | 80 |
| dev，演示一次人工纠正 | 1SA | 16 |
| test，整部书留出 | EST, DAN, JDG | 48 |

安装 Python 后即可使用仓库中的摘录。要重新提取，在项目目录运行以下命令。发布方可能更新在线文件，prepare.py 会检查上述指纹。

```sh
curl -fLO https://ebible.org/Scriptures/engwebp_vpl.zip
curl -fLO https://ebible.org/Scriptures/fraLSG_vpl.zip
python data/prepare.py engwebp_vpl.zip fraLSG_vpl.zip
```
