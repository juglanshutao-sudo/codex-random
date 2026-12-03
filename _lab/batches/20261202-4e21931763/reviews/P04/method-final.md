# P04 方法终审 · 通过

独立评审 /root/science_method，2026-12-03 UTC，环境 Linux x86_64、CPython 3.12.14 标准库。检查对象从 `git archive d24ef171c830ee274c2e4c47b7d8296901c9ad2f:drum-window--4e21931763--p04` 取得。

原绝对时钟脚本对四个基准总计 100,824 个未锚定物理排布重放，保留每种训练最优解的留出范围。新增的四槽反例训练端六解同优，留出为 14–46 拍，避免了单一选中布局代替整组并列解。验证程序检查 2,885 个边界/相位样例和三路径用例。重新生成的 summary.json 与冻结件逐字节相同。[初审](method.md) · [终版运行记录](method-final/regression.txt)

另写检验器对每个物理布局计算绝对时钟，从全部布局重新选各混合负载的先知最优，再直接核算每个候选的最大后悔。四个二路径基准各取 38 个有理配比，得到最小最坏后悔分别为 16、0、8、4 拍/圈，所有初筛并列、按总后悔复筛的并列以及字典序选择均吻合。另构造四路径实例，经公开 CLI 指定混合 1,4,2,0，负载包括自环、跨圈执行以及训练频率为零的路径。对 120 个布局与 220 个九圈混合重新选址，最小最坏值 6 拍，首轮 48 解、次轮唯一。该检验给多路径和训练时未出现路径提供了额外对照。[独立混合负载检验](method-final/minimax_check.py) · [实测结果](method-final/minimax-output.txt)

对连续占比，任一对手布局的优势是占比的线性函数，遍历整个单纯形的最大优势在一个顶点即可取得。对有限对手取最大后同样成立，所以按各纯路径自身最优进行计算有理论依据。已知训练频数的精确布局、固定源码次序、热边贪心和未知频数的稳健布局获得的先验信息在文中明确区分；样例只支持确定性模型内的等待结论。

复核命令在冻结项目根运行，`R` 为本评审 P04 目录绝对路径。

```sh
python -B "$R/method/check.py" .
python -B verify.py
python -B study.py --out /tmp/p04-method-final-replay
cmp evidence/summary.json /tmp/p04-method-final-replay/summary.json
python -B "$R/method-final/minimax_check.py" .
```
