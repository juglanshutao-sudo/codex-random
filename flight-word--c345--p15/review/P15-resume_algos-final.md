# P15 抛接谱工房独立终审

通过。原负拍说明已修正，单球练习的跨界交接、持球动作及长周期在实际导出中与独立的绝对拍递推一致。

评审者 /root/resume_algos，算法及练习谱成品独立评审，未参与实现。被审目录 /workspace/lab-b91e/flight-word--c345--p15，提交 de2a176c693f51df7c49ccddc06fac46445f9038。使用 python /tmp/c345-review-snapshot.py de2a176c693f51df7c49ccddc06fac46445f9038 P15，所有程序从 /tmp/p15-review-ekkz2h9t/flight-word--c345--p15 运行。环境 CPython 3.12.14、Inkscape，复验产物在 /tmp/p15-resume-final/。

## 初审 P15-R1

原命令 python -B flightword.py 501 --first left --start -2 --beats 8 --out /tmp/p15-resume-final/rescore，生成的手谱写明负拍在拍 0 之前、窗口可以包含负拍、前后动作都可能在窗外。第 −2 拍是窗内空拍，−1 是窗内 A 从右手递到左手，上一动作是窗外 −6。与 README 和存档中的 501、423 两份实物相符。重跑初审独立队列 python -B /tmp/p15-resume-oracle.py /tmp/p15-review-ekkz2h9t/flight-word--c345--p15，624 输入中 368 合法、256 非法；71356 个事件拍及最短全体复位通过。快照的 python -B verify.py 也通过。

## V3 实际图、CSV 与独立长周期

- 真实 CLI 输入 501 --ball A --first left --start 1 --beats 1，唯一输出段是从拍 0 左手交叉抛 5 至拍 5 右手，整个单拍窗口中没有动作。以 Inkscape 打开图，两个空心端点、一根跨手实线和居于其间的细窗口带均可见。输入 423 --ball A --start 5 --beats 1 时，CSV 的唯一段为右手从拍 4 持到拍 6，上一动作为拍 0；图中是同一手栏的垂直虚线。另打开并查看两份完整提交图，501 的窗前 −6 和窗后 5 保留为空心节点，窗内 −1、0 是实心节点；423 的 4 和 6 在右栏相连。
- 使用 /tmp/p15-resume-final/longcheck.py 从零构造 61 拍单词，所有高度为 14，在相位 3、4 换成 15、13。A 从拍 0 出发，不调用项目库，逐次加该拍的高度，直到同一谱相位和手首次同时再次出现。首个复位是 1342 拍，其间有 96 个不同动作；单球周期已超过普通输出上限 96 拍。在起点 −100000000000000000000000000027，用 --ball a --first left --cycle 实际导出。按独立周期延拓，97 个与窗口相交的段逐个匹配 CSV 出发、到达、手别、球号及 SVG 实线端点。逐个核对了 SVG 实心／空心节点。第一页的窗前段从 −100000000000000000000000000038 到 −100000000000000000000000000024，末段接回落在窗后。用 Inkscape 渲染 900×6220 图，并以原尺寸查看顶部，30 位起拍、手别栏、动作栏和窗口底色均可区分。
- 独立长谱运行命令为 python /tmp/p15-resume-final/longcheck.py /tmp/p15-review-ekkz2h9t/flight-word--c345--p15。原始控制台输出保存在 /tmp/p15-resume-final/longcheck.txt，导出的三件原始成品保存在 /tmp/p15-resume-final/long/。库内的额外单球队列也完成了 1300 个窗口和 12074 段的对照。
- 三项参照中，423 从优势手两球起练、默认 2 持球及单实体球时空图，均有相应成品或手算例支撑。V3 在单人异步固定循环范围内追踪单球，还未验证真人训练成效、手臂动作和入谱过渡。SVG 的纵向节点间距相等，飞行时长由拍号和动作标签表达，README 已明示。[423 教程](https://libraryofjuggling.com/Tricks/3balltricks/423.html) · [Juggling Lab](https://jugglinglab.org/html/ssnotation.html) · [Knutson FAQ](https://www.jonglage.net/theorie/notation/siteswap-avancee/refs/Allen%20Knutson%20-%20Siteswap%20FAQ.html)
