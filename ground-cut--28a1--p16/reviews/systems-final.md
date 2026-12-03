# P16 独立终审

评审人 `/root/systemscheck`。结论为通过。初评基线 `19e2d136`，终审基线 `b8b398783`。全部命令从后者以 `git archive` 解出的目录运行，临时输入和证书独立于工作树。

## 原图保护与证书核验

复制 `examples/berlekamp-four.json` 为临时 `src.json`，另建立指向它的软链接和硬链接。分别用这三个名称作为 `python3 -B cut.py src.json --certificate 路径` 的输出路径，三次均退出 2，三个别名所指向原图的 1,219 字节逐字节比对一致。正常另存 `python3 -B cut.py src.json --json --certificate result.json` 成功，随后 `python3 -B verify.py result.json` 重建 360 个局面。原覆盖问题已闭环。另将证书首状态的掩码分别改为 JSON false、true、字符串 0、浮点数 0.0，核证器四次均退出 2。

## 教学实例与数学边界

四茎输入共有 14 边，程序报局值 0，左右界 −1/8 与 +1/8，蓝先红胜、红先蓝胜，吻合我在初审直接从 Berlekamp 图 1 转录后计算的结果。新三角局分别运行 `python3 -B cut.py examples/choice.json --play blue-foot --json` 和 `--play crossbar --json`，都轮到红走。前者余值 −1/2、红胜，后者余值 0、蓝胜。

`python3 -B -m unittest discover -s tests -v` 的 13 项全部通过。重跑 `python3 -B experiments.py` 得到 2,391 例颜色互换核对、19,117 次局面复算及 1,023 条短茎编码比对。通过范围为项目规定的有限红蓝正常玩法、最多 18 边及配置的状态预算；四茎的 360 是此具体输入的可达局面数。
