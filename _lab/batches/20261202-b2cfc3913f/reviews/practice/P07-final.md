# P07 接力分图公平性校样 · 独立终验

**通过。** `/root/practice_review` 未参与实现。先核验提交 `9452ab6f2acc76f0c1560cb19d84812bbe8bcf06`，发现不完整的人工基准会使其他完整队也被排除。维护者提交修订后，从 `fcc6836229954c3f30a2b0da49036cf6a241fb04` 取得项目树 `18b5775c077ceab2dd146341ac8bda9ef4296c06` 重新做了整套复验。两次原始结果按时间顺序保留。环境为 Linux x86_64、Python 3.12.14、本机 Chromium。[逐命令与浏览器输出](P07-final.txt)

- **错误恢复。** 在手机视口从工作台选 R1T3、R1T4 两队，人工基准设为 R1T3，保存证书。导入损坏内容 `<broken` 后，工作台显示明确错误，所选两队、基准及显示的 R1T4 均保留。再下载的 6,429 字节证书与错误发生前逐字节相同，CLI 用原始 XML 验证成功。[恢复状态截图](P07-recovery-final.png)
- **基准与支持数。** 对四队松岭案例，互换 R1T1 和 R1T3 两个基准，R1T1、R1T2、R1T4 始终同类，R1T3 单独一类。指定 R1T3 为基准时另外三队显示相对差异，监督同时能看到这三队彼此一致。[完整队组与离群基准截图](P07-groups-final.png)
- **不完整基准。** 将 R1T2 第二棒的两名跑者指定相同的 LegOrder。首次冻结版在指定该坏队为基准后错误显示“无完整分派”。修订版在 CLI 导出的 HTML 和工作台中均保留 R1T1、R1T4 同类加 R1T3 单例，R1T2 排除；各队相对该基准均不可比较。只选完整的 R1T1 时同类数为 1，仍提示缺少另一队互证。[不完整基准复验截图](P07-incomplete-base-final.png)
- **方向及次数。** 独立构造四队单棒文件，两队正走同一闭环，一队反走，一队走两遍。含进出赛段的总次数为 5、5、8、5；正走两队合组，反向与重复各自分组，输出证书重算通过。公开 IOF Step4 的 3 路线、2 队和第二棒三人并行保留，Purple Pen 的 19 路线、72 队及 60/4/8 分组得到复现。篡改一次计数的证书被拒绝。最终版 14 项测试全过。

运行入口为 `python -B -m unittest -v`、`python -B proof.py audit samples/pine-relay.xml --base R1T3 --html team.html --json team.json`、`python -B proof.py verify samples/pine-relay.xml team.json` 及 `python -B proof.py serve --port PORT`。Chromium 以 390 × 844、1300 × 920 两种视口完成导入、换基准、下载、切队及打印媒体检查。静态导出采用本机回环 URL 逐字节重开，满足受管浏览器限制。V1 错误恢复、V3 分组及终验发现的坏基准问题均已闭环。分组支持数自身不裁定实际应发哪张地图。
