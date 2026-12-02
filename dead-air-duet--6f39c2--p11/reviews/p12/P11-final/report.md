# P11 最终独立复验 · /root/p12

审查 5b1ec9a66d44a3c51bcd3b381544c16558345bde，V1 c461eafb503d3195679253f502f23f0b77922600，项目所有者 /root/p11。Python 3.12.14、Chromium 156、PyMuPDF、Poppler。案卷 last-ferry SHA-256 e56be8e01ea5474c70a177bfd6cb41b8598051fce249d5ec25ec68b84b62b8d5，paper-storm 987f202b18a95b4f3a04949341ad191edfc9faa7993a53bc9e076730abaee6ad。

* 上次两个问题均已关闭。用原来导致 KeyError 的 partial.json 和导致错误印样的 stalled.json 重跑 `make_print.py --record ... --out /tmp/review-p12/P11/final-guard`，两次均返回 2，中文解释需要一次获胜的完整记录，目录中的哨兵内容与唯一文件保持完好。复核修正后的 walkthrough 判定发生在排印前。
* 打开并观察两套印件的真实接触印样。角色纸新增可选电码表与起问说明，保持在书写格之上，封存页独立。运行 13 项 unittest，原案及新案的 `verify_print.py` 共检查 12 张 A4；全部通过。独立用新案另一份成功记录重排六页，再将印出的演练页栅格化打开：6 轮、双方最后余行 1/1、交单 DBEAC，并与纸页逐项吻合。
* 先根据两份角色纸的中文线索独立生成候选集合，再比较 PDF 中的每个候选排列：老案 12/8、唯一 CEBDA，新案 12/12、唯一 DBEAC。各自从 AE? 发报，两条独立搜索得到的通关线路分别为 AE?/BD+/DE−/BE−/CE+/AD− 和 AE?/BE+/AB−/AE−/DE+/AC+。两条第三方日志均由交付 CLI 复核成功。后一条用在上述重排印样里。
* 检查 V3 提问策略成果：原作者脚本生成的 JSON 与交付报告字节一致。另行实现了完整分布的逐层正向传播，使用 Python Fraction 而非项目的递归记忆模型。两案、四策略的所有分数一致，包括印刷选频表 49/144 与 115/144，以及两个“最均衡”策略的 0。无约束均匀选码获胜概率分别 993/5000000 和 13331/20000000。这些数值是所定义随机提问规则的概率。真实玩家胜率未测量。

可重跑独立附证：`python3 -B /tmp/review-p12/P11/final_oracle.py SNAPSHOT_PROJECT`。源代码工作树只读。判断：交付的两个案包、复盘、获胜记录重排及模型对照均通过，V1 复核项没有遗留。
