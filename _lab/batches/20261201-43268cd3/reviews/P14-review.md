# P14 独立功能与参照审查

评审 /root/p12。只读审查 f2b255cfb1a68e8260e802f7cf573d2996397cb7 对应的 stable-pair--4326--p14；所有新增市场和变异证书在临时目录生成。

- `python3 -B -m unittest discover -s tests -v` 通过 6 项，含完整 625 个二人市场。按 README 的 solve、audit、compare、enumerate、replay 命令重建六份 evidence JSON，均与归档文件结构及字段一致。工作室算例有 147 个合法分配、4 个稳定解；示例候选列出 3 个阻塞对且退出 1。
- 增加原测试范围外的非方市场。固定 random.Random(432614)，生成 120 个 3×4 / 4×3 双方名单长度和排名均可变的市场，左右名字重合。独立枚举每名左侧参与者从空缺及全体右侧中选取一个的笛卡尔积，丢弃冲突与双方未互列项。在 858 个合法分配逐项用四个名次直接比较核对全部阻塞对；两种提案方向返回各人能达到的最佳名次，唯一性与穷举相符。
- 先逆置左右对象及参与者的 JSON 键顺序，用原左侧证书回放至第 0 步，验证通过。再改动右侧证书最后一个事件的决定，仍请求第 0 步，实际返回 2，提示第 5 步应为 hold。提前查看状态不会放过后续错误。
- 查阅 SageMath MatchingGame 官方文档第 356–369 行的 solve 和 invert 示例，自己运行 compare fixtures/sage-example.json，两端按相同映射还原后与官方完全一致。核读 matching StableMarriage 源码的完整偏好输入模型；P14 支持严格、不完整和未配，README 正确界定二者。NRMP 面向招录的公开说明支持原 README 所述需求，实际多席超出本模型。[SageMath 手册](https://doc.sagemath.org/html/en/reference/game_theory/sage/game_theory/matching_game.html) · [matching 源码](https://raw.githubusercontent.com/daffidwilde/matching/main/src/matching/games/stable_marriage.py) · [NRMP 说明](https://www.nrmp.org/intro-to-the-match/how-matching-algorithm-works/)

在声明范围内通过，无阻塞缺陷。换位工作室例中有 4 个稳定解，而 compare 只展现两个极值；enumerate 可逐个查看中间解。若进一步做教学性深化，可以把两端之间的具体换位参与者列成有前后搭档的变化记录，配合该例解释为什么可能有中间解。
