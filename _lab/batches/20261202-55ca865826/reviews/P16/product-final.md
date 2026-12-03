# P16 · 产品岗位独立终验

评审人为 /root/systems_review，与初验同岗，未参与实现。核对提交 3704e3186d310b87ad4ded9c47b1e18d8e7af834 中项目树 8540bceb696cfe76465bc59dcfd1d0fd3c547c1a，只解包该树，在独立临时目录用 Linux、CPython 3.12.14 与标准库复验。

**终验结论：支持有界输入、单线程正向关系维护与历史证明的声明范围验收。** 两项 V1 数据完整性问题均闭合。

## 独立操作与观测

- Stream 同时开启 verify 与 proofs；第 0 刻新增 app→core，返回后删除公开 added 项并给 removed 加入无关项；第 1 刻撤回该边并新增 a→b，继续清空其 removed、往 added 追加旧边。此前与当前的 snapshot 和 explain 均正确，历史依次只有 app→core、a→b。公开列表的改动不能再污染已封闭结果。
- 将重复 signed_count、time、frontier 各放入第二物理行，分别从 stdin 回放。三次均在任何差量发布前以 2 退出，stderr 准确标出 events line 2 和重复的字段名。
- 通过 CLI 在同一份菱形及含环事件流的时刻 0、2、3 导出 app→core 证书，重新启动进程导出相同字节。前两份叶分别为 app→left→core 和 app→right→core，时刻 3 为空证明。check_proofs.py 重新读取原始规则与事件，独立验证 3 份证书、8 个节点、3 个已封闭时刻。把第 2 刻的第一片叶换成已撤回的 app→left，返回 2 并报告 leaf is not an active input；将时刻 3 的缺席证明改标为时刻 2，返回 2 并报告 membership claim disagrees with reference。

重跑 python regressions.py、python experiment.py、python proof_experiment.py 及 V3 指纹检查。三顶点格雷码正逆实验遍历 1,023 个版本、6,143 个存在及 3,064 个缺席结论；核验 16,274 个节点。连通性实验给出静态最小不动点对照；真实标准库派生数据的另一进程复核得到 1 份证书、4 个节点。相较 Soufflé 的最短高度追溯，这里导出一个实际保留的根据。上述遍历不涵盖任意图的全部转换，持久历史依赖原输入与前沿，有符号前沿适用于单条整数时间线。未发现需阻止当前范围验收的问题。

在该版本的项目根目录运行 python /绝对路径/product-final/recheck.py 即可重做本岗位自编案例。[独立复验脚本](product-final/recheck.py) · [本次实测的原始输出](product-final/observed.json)
