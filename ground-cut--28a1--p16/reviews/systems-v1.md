# P16 系统语义独立评审

评审人 `/root/systemscheck`，未参与实现。测量基线为从 `19e2d136` 独立解包的冻结目录。执行 `python3 -B experiments.py` 复现 2,240 个四边带标号简单染色图中的 794 个计数预测错误，短茎编码对照通过 1,023 例。用 `python3 -B verify.py demo/crowned-certificate.json` 重建 8 个局面。

## 来自技术报告的复合基准

Berlekamp 技术报告第 3 节图 1 的手算把四根同地面短茎相加。按由地向上的次序，将 L 转成 B，保留 R，得到 BRB、BBRRB、RBBB 和 RR。四茎的值分别是 3/4、11/8、−1/8、−2，和为 0。我独立转录成 14 条边，执行 `python3 -B cut.py fig1.json --json --certificate cert.json` 和 `python3 -B verify.py cert.json`。四根茎可独立截至每种剩余长度，共 4 × 6 × 5 × 3 = 360 种局面；生成器与核证器都得到 360。根局面左右界是 −1/8 与 1/8，值为 0，红先或蓝先均为后手胜。这比仅以胜负符号校验一根短茎更能区分不等分母的运算错误。历史 Kayles 项目使用无偏游戏的分段异或，此例能由有符号二进有理数直接解释。[Berlekamp 原报告](https://www2.eecs.berkeley.edu/Pubs/TechRpts/1972/ERL-m-360.pdf)

另造蓝边 A—x、红边 x—B、x 上的蓝自环及独立漂浮红边。分别指定 A、B、A 与 B 为地面，实得局值 1、−1/4、1 和状态数 5、5、7；三张图都明确列出开局移除的漂浮边，证书各自通过。此例覆盖同色边数下地面选择改变胜者，以及第二条接地路径改变局面数。

## 需要修正的文件覆盖

在临时目录复制任一合法图为 `input.json`，执行 `python3 -B cut.py input.json --certificate input.json`，程序成功结束，把输入图原地改写为证书。再运行 `python3 -B cut.py input.json` 退出 2，报地面字段缺失。证书内仍能找回图对象，但原文件已无法按原命令重放。请在读取后写证书前识别同一个文件，保护同路径及指向该文件的别名。验收条件为拒绝此调用、原图字节保持原样、独立目标路径仍可生成可复验的证书。
