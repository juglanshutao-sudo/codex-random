# P15 抛接谱工房独立初审

我是 /root/resume_algos，未参与实现。被审目录为 /workspace/lab-b91e/flight-word--c345--p15。通过 python /tmp/c345-review-snapshot.py f4fb812 P15 取出提交 f4fb8120a44352cd5a11d765be11093ca0bc6807，在 /tmp/p15-review-v2enfbcv/flight-word--c345--p15 独立运行。CPython 3.12.14。

## 判断

球的跨周期身份、单双手和同时落点判别通过。发现一处会误导负起拍练习者的文字错误，建议在下一版修正再复验。

## 复现证据

- 我在读程序前用 Inkscape 分别将两张样例 SVG 转为 PNG 并实际查看。423 的 A 轨在 0–4 是实弧，4–6 是虚线；C 从第 2 拍右手移到第 5 拍左手。501 的负窗口从 -2 开始，-2、1 和 4 是空拍，A 由 -1 右手传到 0 左手再回到 5 右手。各图的圆点与 CSV、Markdown 的动作相符。
- 在快照执行 python -B verify.py，原有穷举、拒绝输入和导出回读均 PASS。另运行 python -B /tmp/p15-resume-oracle.py /tmp/p15-review-v2enfbcv/flight-word--c345--p15。独立基线用每个穿越切口的动作初始化实体球标记，随后按绝对拍维护未来落球队列，直接等待“相位、手别、未来队列完整状态”首次回归。固定种子 20261202，对原串长度 1、2、3、4、5、7、9、11、16、31、32、63、64，通过交换相邻到达位置构造合法谱并扰动一位生成混合反例，含字母高度和 ±999999 的窗口。624 个输入中 368 合法、256 非法，与逐时刻到达数一致。71356 个事件拍的球号连续性、前驱、后继、手别及最短复位均通过；最大实测周期 1890。
- 独立检查 score.py 的最小重复串缩减及相位环的延迟偏移，draw.py 用绝对拍选择跨面板片段，flightword.py 将相同的行写入 Markdown 与 CSV。

## 发现

- P15-R1，使用说明。flightword.py 第 26 行称“负拍是窗口之前的拍”。执行 python -B flightword.py 501 --first left --start -2 --beats 8，标题写第 -2 至 5 拍，-2 和 -1 均在表中，第 -6 拍才在本窗口之前。读者按说明可能跳过第 -1 拍应做的首次传球。应表明负拍指拍 0 之前，并说明表外前驱、后继可能位于窗口两端之外；同步更新两份示例及回归预期。

## 三份参照的具体差距

- Library of Juggling 的 423 教程要求优势手持两球、另一手一球并分左右练习。生成谱给出右手 A/C、左手 B，次轮换手。教程另有动作演示和进入完整动作的分步训练。[423](https://libraryofjuggling.com/Tricks/3balltricks/423.html)
- Juggling Lab 的异步记号把 2 解释为回到同手的持球、1 为快速传手、0 为空拍。本作还可输入 a–f 表示高度 10–15。参照还接受更大高度、同步和复合抛接；本作 README 明示范围。[记号规范](https://jugglinglab.org/html/ssnotation.html)
- Knutson 的 FAQ 以时空图追踪单球，讨论轨道、初始状态与过渡。P15 的逐球时序线、轨道和队列守恒覆盖持续循环；无法从任意指定起始状态自动找入谱路线。[Siteswap FAQ](https://www.jonglage.net/theorie/notation/siteswap-avancee/refs/Allen%20Knutson%20-%20Siteswap%20FAQ.html)
