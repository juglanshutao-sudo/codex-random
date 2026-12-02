# 折线议会 · Crease Parliament

把一条双面选票折成一堆。两枚同印在折缝中相遇，所属党派得一票。你可以亲手为对手封上一票，再用留下的反手夺回多数。圆印 O 先行，方印 X 后行。电脑能看到的正反面、票号和每一层，你也能看到。

离线终端游戏，使用 Python 3.10+ 标准库。进入此目录即可开局。

```sh
python play.py play --lesson contact
python play.py play --lesson swing
python play.py play --side square --seed 12 --width 10 --save my-roll.json
python play.py replay my-roll.json
```

## 第一折

在双票教程输入 `L1`。票一的正面 O 与票二的正面 O 贴合，圆印得票。终局上层是背朝上的票一，下层是正朝上的票二。输入 `python play.py rules` 可看四票示意。

1. 每张票开局正面朝上。牌面串 `OX` 表示正面圆、背面方，点号为空白。屏幕上 `#3B X/O` 表示票三背朝上，上面方印、下面圆印。每列从上往下读。
2. 每手选左端 L 或右端 R，折入从一列到现有宽度一半（向下取整）的整列。同一折线内的列从近到远叠上固定列，每个移动堆整体倒过来。
3. 两个原先朝上的面现在贴合。圆圆给圆党一票，方方给方党一票，其余组合均为零。既成接缝永久封存，之后整堆翻转也保留得票。
4. 宽局每六列分组，组头标出现列范围。深堆可在会中输入 `查看 1`（或 `pile 1`）逐层读第一堆，封缝注明相贴印记与得票。每次翻堆列出旧列映射，以及移动票片从顶到底的旧序和新序。
5. 剩一堆时结束。分高者赢，平分和局。屏幕按终堆相邻面重计并显示实际堆叠。纸上试玩可在每票的两面都写同一票号，按屏幕顺序铺开。

## 开会与复盘

| 目的 | 命令或会中输入 |
|---|---|
| 列出教学目标 | `python play.py lessons` |
| 两个人面对同一终端 | `python play.py play --side both` |
| 旁观精确对局 | `python play.py play --side watch --seed 0` |
| 方党残局：只有一手抢下多数 | `python play.py play --lesson minority --side square` |
| 重走自己的纸面折法 | `python play.py line --cards XO O. O. XO --moves L2 R1` |
| 指定失手、让双方最优收束 | `python play.py line --lesson swing --moves R3 --finish` |
| 保存、续局 | 会中输入 `save my-roll.json`，以后运行 `python play.py play --load my-roll.json` |
| 查看最优预测、规则、暂停 | 会中输入 `提示`、`规则`、`退出`，也可用 `hint`、`rules`、`q`。启动时加 `--save FILE` 会在正常结束或暂停时写入。 |

三个可玩局谱依次练习一条新接缝、带已有堆的残局、失手后的终局核票。[第一折](examples/01-first-contact.json) · [方党残局](examples/02-minority-to-move.json) · [丢掉多数](examples/03-lost-majority.json)

## 精确对手

未来的新接缝只取决于各堆露出的上、下两面和行棋方。电脑记忆化搜索全部合法折法，圆党最大化终局的圆减方票差，方党最小化它。镜像局可共享分值。并列最优按 L1、R1、L2、R2 等顺序选择。对局本身始终保存全部物理层。种子用 SHA-256 的确定性字节流发票，局谱直接保存开局双面与折法。读回时逐手重演。

支持 1 至 12 张票，单票直接和局。100 个 12 张公开种子的冷缓存计时和执行环境见[测量](evidence/v1-timing.txt)。复测用 `python -B evidence/bench.py`。测试用 `python -B -m unittest discover -s tests -v`，覆盖全树物理纸片对照、不同执方、保存续局和命令行。 [阶段与参考](evidence/stages.md)

### 找到丢票的第一手

```sh
python play.py replay examples/03-lost-majority.json --coach
```

教练在每手之前重新计算双方最优应对，找到行棋方第一次损失终局票差的位置。样例中，圆印第一折选 R3，将可保的 +1 变为 −1。教练列出四个并列最优手，走出实选 R3 和替代 R2 之后的两条完整续局，分别得到方印 1–0 与圆印 1–0。两条线均附有可复制到终端的重演命令。

会中暂停的局谱也能分析。出现“已走折法均保持最优票差”时，结论覆盖已存的折数。教练以票差判断让分，领先方仍获胜也可能少赢一票。终局裁判直接按带票号的全层朝向查相邻实体面，核对逐折记分及教练预言。[完整运行记录](evidence/v3-coach.txt)

[本批来源与使用条件](../_lab/batches/20261201-228c491e5f/sources.md) · [独立审查](reviews/README.md)
