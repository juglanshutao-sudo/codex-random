# 参照与边界

2026-12-01 查阅。此游戏以演绎推理的体验为立项依据，未开展访谈。参考材料均仅作原理或功能比较，未复制实现、插图或教程段落。

- Simon Tatham 合集《Guess》作者手册第 15 章。实际阅读键盘、点色、数字标签、提示、胜败揭晓与可重复颜色参数说明。它提供了一条可以对照的完整单人玩法；本作常显数字、固定 6 色和 4 位，加入可审计的候选收缩、场记。未运行该合集，也未做自定义棋盘。[手册](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/guess.html)
- D. E. Knuth《The Computer as Master Mind》。实际阅读论文的重复色定义、首轮 1122、最坏桶准则、候选外查询的例子和并列时的取舍。V0 复算文中 2532/3523 的重复色反馈。V1 限制候选内查询，后续以全部 1,296 个隐藏串验证同样采用 1122 的不同策略。[论文](https://www.cs.uni.edu/~wallingf/teaching/cs3530/resources/knuth-mastermind.pdf)
- Tino Weinkauf 的 Mastermind 解树说明。实际阅读构造算法与交互树的导航目的，理解每条边对应一种反馈。我们的回放沿玩家实际路线重算每轮候选，聚焦每次选择的代价。未运行作者的 Python 或 GraphViz，没有移植静态树。[作者页面](https://people.kth.se/~weinkauf/notes/mastermind.html)
- WebGamesOnline Codebreaker 的规则与游戏页面文本。页面提供重复色选项，规则记录先选择颜色、再选位置、确认前可调整的流程。我们的默认规则允许重复，支持从左到右快速排珠和点位回改。仅查阅规则与界面文本，没有试玩该站。[规则](https://www.webgamesonline.com/codebreaker/rules.php)
