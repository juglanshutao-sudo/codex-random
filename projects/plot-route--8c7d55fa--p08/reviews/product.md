# 落笔路书 · 独立产品验收通过

20261201-8c7d55fa-P08，评审任务 /root/visual_review，UTC 2026-12-02。冻结提交 02c08a26f95fb09c0ce791555cf0fb56faefd074，项目版本 0.3.0。Linux x86_64，Python 3.12.14，Pillow 13.0.0。按 git ls-tree -r 提取的 Git blob 对象名逐个核对 27 个文件字节，所有输出写入独立临时副本。

先打开 postcard-proof.png，可从并排图上的橙色抬笔线直接看到跨纸折返显著减少。另用 librsvg/Cairo 实际栅格化并打开 plot.svg，能看到青色海岸线、红色太阳、标记与下方刻度，成品上没有比较图中的行程虚线。

## 从原稿到可重开的成品

在项目目录执行 python -B plotroute.py plan examples/postcard.json NEW，然后用 audit examples/postcard.json NEW --optimality、replay examples/postcard.json NEW --step 15 --points 和 proof examples/postcard.json NEW NEW.png 检查。15 笔、2 层；空移 1719.900→341.543 mm，墨线 1328.965 mm，复算最优差 0。第 15 笔 beacon 为锁向三点，结束于 (60,24)，停车至原点 64.622 mm。逐字节 diff 核对新生成账单和 SVG 均与随附示例相同。

交付文件的 SHA-256：

- route.json，e3df39b26ee8ce820565b6bc6323e50ff7ca75b60473aa73bfab70ebcbf6fd65
- plot.svg，1b0d507567663ca6e50a141a76babc7881e2af218cb12e714161efe4ffb40a58
- 比较图，d8a1a52211fb2ee9c80e9cd9e6e6a573f02a757c0b5e28e5484f1c68e45dfcb4，与首次打开的随附 PNG 相同。

## 独立反例与审计

在 examples/cross-layer.json 上指定停车 (11,4)，首层追加可反转闭环 [(16,4),(18,8),(16,4)] 与锁向双重点 [(4,2),(4,2)]，第二层追加可反转三点 [(16,3),(12,5),(10,1)]。6 笔两层，另写 itertools.permutations 与方向组合从输入直接穷举 384 条合法路线并计入停车，最优空移 40.21727566218236 mm，对应源序 48.68493102593373 mm。正式 plan --mode exact 和 audit --optimality 相符。逐笔从 SVG 读出实际坐标，与源点按账单方向逐个相等。末笔回放给出停车 10.198 mm。

在三份独立成品副本中分别改锁向笔 dot 的 reversed、改 SVG 第一条折线点列以及只在输入末尾增添换行，audit 都返回 2，分别报告非法方向、SVG 与核验图层不符、源 SHA-256 不符。重用输出目录返回 2；非法锁值输入返回 2，未留下输出目录。

python -B -m unittest -v 通过全部 9 项；python -B study/feasibility.py 的 4 条路径中逐层先定案得 14.055385 mm，同批优化得 12.123106 mm。python -B benchmark.py 复现 20 个固定种子中 17 个改进、9 个达到最优，最大差 67.846212 mm。审看了 planner.py、routebook.py、plotroute.py 的求解、打包与重新核验边界。图稿、独立小样与基准皆为软件输入，未接绘图仪，毫米空移结论未换算为实体机耗时。
