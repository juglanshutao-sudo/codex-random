# 开发与核验

| 阶段 | 目标与实际修改 | 实操及证据 |
|---|---|---|
| V0 | 将立项时的双面暴露模型换成四张有票号的物理票。用独立短程序枚举全部终堆，按相邻面计票。 | [四票探针](v0_paper.py) 与[全部终堆](v0.txt)。L2 同时封出 OO 和 XX 两缝，让移动者和接缝归属分开。 |
| V1 | 双面有向堆、真端折、公开种子、精确电脑、教学、局谱与续局贯通。 | [九项实操及单测](v1-tests.txt)、[带失手的完整对局](v1-lost-majority.txt)、[12 格求解耗时](v1-timing.txt)。用独立铰链坐标+终堆全树检查中间态最优值。 |

### 参照落实

- Fold-it 用折叠示例展示动作前后，清楚交代折线的位置。规则页的 `A B | C D` 示意和每手新接缝清单借鉴这种呈现。这里每票两面有独立的印记，盖住的面决定得分。[Fold-it 出版方规则](https://happybaobabfiles.s3.ap-northeast-2.amazonaws.com/Rules_ENG/Fold-it_rules_EN_web.pdf)
- Tak 的公开堆层让双方可以预察堆移动。游戏将每列逐层显示，印上票号、正背和朝向。翻面后归属由接缝决定，任何一手可以同时给两方计票。[Tak 作者规则](https://crabfragmentlabs.com/tak)
- Foldology 以渐进折题训练空间推理。这里依次加入同面贴合、双折缝、方党残局和会改变胜负的首折；公开局谱能重放并按终堆重计。[Foldology 官方说明](https://foldologypuzzle.com/)
