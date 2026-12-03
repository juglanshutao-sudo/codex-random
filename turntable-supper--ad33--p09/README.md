# 转到你跟前

外婆面前的藕只剩一片。转盘再动一格，阿桥够得着毛豆，外婆那双筷子却要落到空处。你是这一桌的主人，负责九次上菜和转盘。收席时，六位客人都要吃到至少两份，其中至少一份是自己的心愿菜。

**纸桌开席。** 下载 [五页 A4 打印包](print/supper-a4.pdf)，单面、实际大小打印。第一页校准线应长 50 毫米。剪下第二页的圆盘、需要的菜签和份签，把圆心与第一页重合。准备铅笔和一枚纸扣，或用手指压住圆心拨动。第三页是规则和六张可剪席卡。第一次用第四页的《河埠头的家宴》，熟悉后换第五页的《赶末班渡船》。一次只用一张菜单，余下动作全都公开。

![挑战菜单第六回落筷前的活动内盘，显示阿桥前的 A 格还留着一份毛豆，以及九回合后六席的实得分餐](evidence/supper-in-play.png)

## 桌上怎么走

1. A 指 1 席。按菜单把六格初盘摆好，席位保持固定。字母、菜签和剩余份数一起跟内盘转。
2. 打开本回合的菜单行。三道候选任选一道，补进 **字母最靠前的空格**。有空格必须上菜，整盘已满则跳过。其余候选作废。
3. 内盘可停，可顺时针或逆时针转一格、两格。顺转一格使原在 1 席的 A 指到 2 席。
4. 本回列出的两席各从正前方夹一份。写下吃到的菜或“空”，吃到自己的心愿就画圈。取完最后一份清掉菜签。每三回为一轮，轮间保留盘面。
5. 第九回后核账。看每个人的三筷是否至少有两份实菜、一个圈。想比较两种策略，可在相同菜单上重玩。

## 无纸试玩与复盘

需 Python 3.10 或更新版本；游玩、求解和测试都只用标准库，无需安装模块、联网或启动服务。在本项目目录运行：

```sh
python3 -B table.py play river
python3 -B table.py play ferry --save my-table.json
python3 -B table.py replay ferry my-table.json
```

屏幕逐席显示朝向、余量、心愿与实得份数。输入两个整数，例如 `3 -2` 是“选第三道，逆转两格”。`m` 可查看余下亮席和候选菜；满盘时菜号为 0。输入 `q` 提前收盘，配合 `--save` 留下局谱。用 `play ferry --after my-table.json` 接着玩。项目外可把 `table.py` 换成脚本路径，内置菜单按脚本位置查找。

```sh
python3 -B table.py solve river
python3 -B table.py replay ferry replays/ferry-win.json
python3 -B table.py replay ferry replays/ferry-missed-beans.json
python3 -B table.py solve ferry --after replays/ferry-fourth-turn.json
```

求解器采用深度优先搜索，优先考虑即将结束用餐的人。它跳过已经证明失败的状态，并按人头的剩余亮席次数剪枝。返回码 0 表示正常完成，求解返回 1 表示从给定局面无胜解，2 表示文件或输入错误，3 表示节点预算耗尽，结论仍未知。默认上限 120000，可用 `--nodes` 调整。求解给出一条胜局，不计算最优解或所有胜局。局谱的菜单指纹须吻合。

自定义菜单可复制 [挑战菜单 JSON](recipes/ferry.json)。`initial` 按 A–F 填六项，空格为 `null`，菜碟为 `["豆", 2]`，份数支持 1–3。`wishes` 按 1–6 席填入六种菜简称中的任一项。`lights` 是九对不同的 1–6 席号，`offers` 每行三碟、共九行。终端入口接受自定义菜单路径。纸本的姓名与心愿、两套菜单是固定的。

## 回看自己的失败局

一桌没有吃齐，收席时输入 `r`。也可以读回已保存的局谱，或者照纸上圈选的菜号与带正负号的转格逐行录入：

```sh
python3 -B table.py review ferry my-table.json --save-win rescued.json
python3 -B table.py review ferry --paper
```

复盘保留尽可能多的原动作，找到再晚一步就无法全桌达标的地方。你会看到换手前的六席盘面、原手与可救的一手，以及从那里完整走到胜局的菜号和转格。原局未达标者还会显示末次亮席、原碗和替代局的碗。换一手后可能也需要调整后续动作。

以独立盲审玩家的《赶末班渡船》为例，直接运行下面三条命令。前两条查出第四回上豆仍有胜路，核对完整九回的替代局。第三条把原来的前三回摆好，让你亲自决定第四回。

```sh
python3 -B table.py review ferry evidence/revision/blind-supper.json --save-win rescued.json
python3 -B table.py replay ferry rescued.json
python3 -B table.py play ferry --after evidence/revision/blind-supper.json --through 3
```

纸上保留原菜单的圈和记号，按初盘图摆回去，重走前三回，在另一张菜单上记改走的路线。每人的记录格印有“末亮”，表示这位客人最后可以夹菜的回合。本桌阿桥在第六回末亮，第四回起毛豆已经无法补给他。[原局输入](evidence/revision/blind-supper.json) · [原手与替代一手](evidence/revision/v3-after.txt) · [完整替代局](evidence/revision/blind-rescued.json)

复盘也接受只走了一半的 JSON 局谱。它能分别识别仍有胜路、已经失去胜机、原局已胜，以及自定义菜单开席就无解。默认总预算为 120000 个搜索节点，`--nodes` 可调整。预算耗尽返回 3，同时保留“未知”的结论和已有文件；指定的替代文件仅在取得九回胜局时写入。目标是六人同时达标，同一份菜单中不同玩家可能在不同回合失去胜机。[另一桌的第五回](evidence/revision/other-table.txt)

## 第四回的那碟豆

挑战胜局的前两次亮席让阿桥吃了笋和芋，肚子已经吃够，心愿还空着。第四回的 A 格选毛豆，保留两回。第六回阿桥从 A 夹豆，下一回他就离席。只把第四回换成第一道藕，两桌实得份数仍完全相同，阿桥的三筷却变成“笋、芋、藕”。从换菜后的第四回盘面穷尽可能的后续，均不能补救。第七回虽然还能上豆，阿桥已经没有筷次。[胜局逐筷记录](evidence/ferry-ledger.txt) · [对照局谱](replays/ferry-missed-beans.json) · [分支检验](evidence/study.json)

| 菜单 | 每回只挑当下最合算的一手 | 2,000 桌均匀随机动作 | 搜索所得胜局 |
|---|---|---:|---|
| 河埠头的家宴 | 全桌达标 | 19 胜 | 6 人各吃 3 份 |
| 赶末班渡船 | 阿桥没吃到豆 | 0 胜 | 5 人吃 3 份，阿满吃 2 份 |

近视策略依次最大化全桌已达成心愿数、每席最多计两份的实得总量、总份数。并列时取候选顺序，转法按原地、顺一、逆一、顺二、逆二。随机策略在当回合法候选、合法转法中独立等概率选取，种子 0–1999。结果描述这两份固定菜单及指定策略，无法推断真人胜率。作者做了终端整局试玩与逐页屏幕检查，尚无人类盲玩或实体打印记录。[随机原始局谱](evidence/policy-trials.csv) · [交互入口试玩](evidence/played-river.txt)

## 核验与重制

```sh
python3 -B -m unittest -v test_game test_review
python3 -B v0/table4.py /tmp/supper-four
python3 -B inspect_game.py /tmp/supper-study
/usr/bin/python3 -B src/press.py /tmp/supper-a4.pdf
/usr/bin/python3 -B src/replay_plate.py /tmp/supper-turn-six.png
/usr/bin/python3 -B v0/paper4.py /tmp/supper-four.pdf
python3 -B check_print.py /tmp/supper-proof
```

- [四席原型](v0/four-seat-template.pdf) 每格三份、六回合、每次转动上限一格。729 条完整转法中有 43 胜。首回不动让北、南都错过心愿，接下来仍有补救。[原始枚举](v0/four-seats.csv) · [证据摘要](v0/four-seats.json)
- [七组规则测试](test_game.py) 覆盖满盘、空盘、末份移碟、字母补位、非法动作、局谱混用、截断输入、求解预算、胜局及不可能补救的反例。另用“按固定席位搬动六个碟子”的独立模型交叉检查 1,000 桌与每回合的份数守恒。[实跑结果](evidence/tests.txt)
- [六组复盘测试](test_review.py) 验证首回、末回、未知预算、初盘无解、另存保护和真实子进程里的纸面录入、原局倒回与胜局重放。与原有测试合计 13 组。[干净目录运行结果](evidence/revision/tests.txt) · [纸局输入回执](evidence/revision/paper-session.txt)
- 生成 PDF 和回放图需 Pycairo、Noto Sans/Serif CJK SC 与 DejaVu Sans Mono。Ubuntu/Debian 可用系统的 `python3-cairo`、`fonts-noto-cjk`、`fonts-dejavu-core`。已生成的 PDF 嵌入字体子集；普通 PDF 阅读器可直接打印。[五页实渲染](evidence/sheets-overview.png) · [黑白页](evidence/ferry-monochrome.png)
- `check_print.py` 使用 PyMuPDF 和 Pillow 读取项目中交付的 PDF，检查页数、A4 纸幅、校准线、字体嵌入、文字边界，并重新生成每页预览。两项工具只用于验印。[尺寸与字体结果](evidence/paper-check.json) · [各阶段过程记录](ITERATIONS.md)

## 设计依据与参照差距

- 《Azul》从工坊拿走一色后，将余砖推入公共区。这里把“拿走后，别人眼前还剩什么”落实在每碟可数的份额上。玩家要拨动共用转盘，转一次同时影响六席的可达位置。[Next Move 官方规则](https://cdn.svc.asmodee.net/production-nextmove/uploads/sites/4/2024/06/EN-Azul-Rules-Next-Move-web.pdf)
- 《Sagrada》的公开骰池要求在局部放置限制与长期目标间取舍。这桌饭用固定座位、每人仅三次的起筷机会和最后一次亮席形成期限，所有人的底线共同决定输赢。[Floodgate Games](https://floodgate.games/products/sagrada)
- 《Sushi Go Party!》通过不同菜单改变选牌与组合计分。此作把可换菜单落实为初盘、逐回候选和亮席表；只有实际夹进客人碗里的食物计数。[Gamewright](https://gamewright.com/product/Sushi-Go-Party)

本作的代码、布局、菜图与文字采用 [MIT 许可证](LICENSE)。PDF 的中文与等宽字体子集分别保留 [Noto 字体许可](licenses/Noto-CJK-copyright.txt) 和 [DejaVu 字体许可](licenses/DejaVu-copyright.txt)。外部桌游仅作机制研究，未收入其图片、牌面或规则书原文。
