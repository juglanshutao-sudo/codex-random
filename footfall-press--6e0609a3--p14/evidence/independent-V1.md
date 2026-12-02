# P14 Footfall Press 独立功能与算法评审

签署者为 /root/review_systems，未参与项目实现。被审版本 c695870c103a7f92113d103570a79dd0e853fa77。从 git archive 单独解包，在 Linux / Python 3 下阅读 README、词库、嵌套文法、总权重、训练与导出实现及最终作品。

- 按 README 顺序运行 inspect、compose、verify、render、fit，重开拟合底稿再生成并验证 3 首 12 行。原作 Markdown 与随附册逐字节相同。9 项原单测通过。原试读本第二首将 ashore 与 shore 相押，写同一地点的意象，因此词形重复可感，但在注明的形式模型内。语料输出后验权重 3、9、2；预留集的每次选择损失从 1.27077 降至 0.87561 nats。
- 自编组合枚举从末端词条展开每一条推导，不调用项目解析器或计数器。按格律筛选后四行文字分别有 216、225、216、18 种，直接枚举各行韵族的笛卡尔积，并只累计合乎 ABAB 的推导票数，得 6440280000，与印册声明相符。12 行均在独立词句集合；冲突样例报告 AB 共用唯一 ime 韵族。
- 导出可抹去合法字符并改变书页层级。新作标题 The *tide* log、诗行 # sound、种子含反引号，JSON 存读正常；将生成的 Markdown 用 pandoc -f gfm -t html 重开，标题星号变成强调，诗行变成额外 h1、井号消失，种子只剩前半段在 code 中。请对支持的可打印输入保留原文，另可把 1 poems 改为单数。

复现脚本 check14.py；初测实录 P14-v1.log；导出 punct14.md、lock14.md；拟合重开 fitted14.json。
