# P15 · 产品岗位独立终验

评审人为 /root/systems_review，与初验同岗，未参与实现。核对提交 aed28b741ae543e539084fbab098b90f62bdf7f5 中项目树 c4ca8c6e4a8209c802367805f18c2a1415e2a81e，只解包该树，在独立临时目录用 Linux、CPython 3.12.14 与标准库复验。

**终验结论：支持在有限整数时间、先观测后行动的模型范围内验收。** 全情景回放限额及负证书复核两项均闭合。

## 独立操作与观测

- 以同一构造重建初验反例。H=15、五个可控事件分别固定在 0、无偶发边。check 允许 1,048,576 次离线候选检查后保存策略。新进程以 --all 和 --durations '{}'、预算均为 16，输出完全相同的一次成功回放。预算为 15 返回 UNKNOWN、verified=0、required_steps=16，清楚区别于不可控。
- 重新求解 before 并保存负证书。verify-counter 从原网络复核了 5 种工期、2 个决策节点和 3 个失败叶。独立修改 JSON：删除 t=1 的一个动作分支、把等待的失败见证由 Ready=2 换成可以等待的 Ready=3、将 horizon 中可行情景伪报为不可行。三种改动均返回 2，各有指向具体错误的诊断。verify-budget=0 返回 UNKNOWN。
- two_stage 的可控 Start 激活 Ready，Ready 又激活 Sound，并有独立 Badge。以 check/compact 写入新的树和图，在新进程穷举 12 个情景、96 世界刻。两种形式的动作、观测、最终时刻逐条一致；另按工期公式验证每份时刻表上 Start=1、Ready=1+工期、Sound=Ready+工期、Curtain=Sound+1。把根的出边改指自身，加载失败，进程退出 2。after 图分派实际逐行观察 Ready=4，最终拉幕时刻 5。

重跑 python experiments/reproduce.py 与 V3 指纹清单。独立对公开 CLI 与保存物核对，不以作者自评代替复验。相比 Morris 的动态策略，以上统计只适用于有限时刻和明确的观测顺序。策略图共享相同后缀，不能据此声称是连续 STNU 的最少边数可分派图，也没有一般数据的固定压缩率。未发现需阻止当前范围验收的问题。

在该版本的项目根目录运行 python /绝对路径/product-final/recheck.py 即可重做本岗位自编案例。[独立复验脚本](product-final/recheck.py) · [本次实测的原始输出](product-final/observed.json)
