# 项目展示 · 20261201-7ef6eccb27

这里有 16 个可以下载体验或复现的项目。网页作品用本机静态服务器和浏览器运行，命令行作品请在各自的项目目录执行示例。此批没有部署在线版。环境、完成状态与审查结论见[批次报告](report.md)。

**第一次体验可以从这三件开始。** [旋席剧场](#p13-旋席剧场)适合先玩一局，试着只换相邻的两个座位，用三轮投票完成委托。[配料缺口台](#p08-配料缺口台)把缺料和代料约束变成一份能复核的拣料方案。[方向平均的盲区](#p03-方向平均的盲区)用两个罗盘样例说明何时该报告方向，何时应当拒报。

## P01 文本锚点实验

比较两份逐行稿件，生成并回放补丁。先用唯一共同行的最长递增子序列固定锚点，再对间隙求精确最长公共子序列，比较补丁长度与计算量。V3 的 69 条对照记录含两组实际代码改动，三种方法均把原文回放为目标文本。 [源码与说明](../../../anchor-diff--7ef6--p01/) · [V3 结果](../../../anchor-diff--7ef6--p01/evidence/v3.json) · [独立审查](../../../anchor-diff--7ef6--p01/reviews/final.md)

运行 `python anchor_diff.py compare examples/before.txt examples/after.txt`。

## P02 方差的有效位

对偏移量很大、波动很小的读数，比较原始矩、Welford 和分块归并等方法，以实际存入的 binary64 样本的精确有理数方差为参考。V3 的 ULP 压力实验中，先平移再做残差校正的方法在 288 个条件下的绝对误差均小于 Welford 及平衡归并。各分块条件复用了样本。 [源码与说明](../../../centered-moments--7ef6--p02/) · [逐次误差](../../../centered-moments--7ef6--p02/evidence/ulp-sweep.csv) · [独立审查](../../../centered-moments--7ef6--p02/reviews/final.md)

运行 `python variance.py --input examples/telemetry.txt --offset 1e12 --chunk 2 --shifted`。

## P03 方向平均的盲区

把角度变成单位向量，合向量足够长才报告方向。先估计跨过 0° 的读数，再看相反方向混在一起时会发生什么。V3 在同样的 60 个读数与 5° 扰动条件下，固定均分的双向组报告 0/1,500 次，组别独立抽样时报告 88/1,500 次。 [源码与说明](../../../compass-resultant--7ef6--p03/) · [V3 分组结果](../../../compass-resultant--7ef6--p03/evidence/v3/membership_summary.csv) · [独立审查](../../../compass-resultant--7ef6--p03/reviews/final.md)

分别运行 `python compass.py estimate examples/seam.json` 和 `python compass.py estimate examples/opposing.json`。

## P04 夹逼求根账

用端点割线提议下一点，区间收缩不足时回退到二分，按相同的宽度与调用预算比较算法。原注册数据中，混合方法的中位调用节省为 26.7%。V3 的 135 组配对压力测试中，平根上混合方法反而多用约 22–23 次调用。 [源码与说明](../../../bracket-ledger--7ef6--p04/) · [主实验](../../../bracket-ledger--7ef6--p04/evidence/summary.json) · [敏感性实验](../../../bracket-ledger--7ef6--p04/evidence/sensitivity.csv) · [独立审查](../../../bracket-ledger--7ef6--p04/reviews/final.md)

运行 `python cli.py solve quadratic_-3_1 --method hybrid --budget 128 --tolerance 1e-8`。

## P05 请求占时对照

离线比较两次网页加载的 HAR，将总跨度差拆成空闲、累计请求用时与并行重叠三部分。一次复测中，同一对 Chromium 导航的 HAR 与 Performance Timeline 分别测得并行版缩短 266.983 ms 和 266.300 ms，两个接口的峰值并发计数不同。 [源码与说明](../../../har-occupancy--7ef6--p05/) · [成对记录](../../../har-occupancy--7ef6--p05/evidence/paired.txt) · [独立审查](../../../har-occupancy--7ef6--p05/reviews/final.md)

运行 `python clockhar.py compare examples/sequential.har examples/parallel.har`。

## P06 分段面团称量单

输入面包配方、份数与秤的刻度，打印预发酵称量、最终加料和分割单。工具按烘焙百分比换算，再在秤的刻度上配平。13 份黑麦示例用完 1,218 克面团，分成 8 份 93.5 克和 5 份 94 克。 [源码与说明](../../../mix-ticket--7ef6--p06/) · [称量单](../../../mix-ticket--7ef6--p06/evidence/rye-ticket.txt) · [独立审查](../../../mix-ticket--7ef6--p06/reviews/final.md)

运行 `python mix_ticket.py examples/rye.json --pieces 13 --piece-g 93.7 --scale-g 0.5`。

## P07 针数放码簿

从定型后的针织小样生成袖片逐行加减针表，保留花样循环、两端平织与可操作的行奇偶约束。示例从 20 针织到 26 针，共 24 行。另一示例要求六次加针，原长度只允许一次，V3 算出最短可行高度为 5 厘米。 [源码与说明](../../../gauge-shaper--7ef6--p07/) · [加针容量记录](../../../gauge-shaper--7ef6--p07/evidence/capacity.json) · [独立审查](../../../gauge-shaper--7ef6--p07/reviews/final.md)

运行 `python shaper.py examples/sleeve.json`。

## P08 配料缺口台

用 BOM、料箱库存和获准代料表，算出最多能装几套，给出拣料清单和最小割证明。V3 还能规划再装一套所需的最少补料量。576 个双物料行小规模实例由独立枚举重算，得到相同的最少补料量。 [源码与说明](../../../kit-shortfall--7ef6--p08/) · [补料结果](../../../kit-shortfall--7ef6--p08/evidence/xy-restock.json) · [V3 验证](../../../kit-shortfall--7ef6--p08/evidence/v3.txt) · [独立审查](../../../kit-shortfall--7ef6--p08/reviews/final.md)

运行 `python kit.py --replenish examples/workbench.json`。

## P09 名字织谱

从一句名字短语生成四综织机的穿经、提综和踩踏工作单。字母组映射到综框，必要时补入过渡经线，并检查双面循环浮线。V3 的独立工作单读取器复算了 416 个格点和 11 处接缝浮线记录。 [源码与说明](../../../warp-letter--7ef6--p09/) · [织机工作单](../../../warp-letter--7ef6--p09/examples/seam/loom.svg) · [V3 验证](../../../warp-letter--7ef6--p09/evidence/v3.json) · [独立审查](../../../warp-letter--7ef6--p09/reviews/final.md)

运行 `python warp.py name "Wren Alder" my-wren`，在浏览器里打开生成的 `my-wren/plate.svg`。

## P10 折痕顶点诊断

输入折线文件或单顶点扇区角，定位局部山谷折约束冲突，或导出候选分配。V3 加入 Hull 最小角连续段规则后，过去漏过的 `MMMMVV` 反例在一个搜索节点内被排除，并指出三条关联边。全局折叠与层序仍需另外检查。 [源码与说明](../../../crease-census--7ef6--p10/) · [冲突证据](../../../crease-census--7ef6--p10/evidence/v3-witness.json) · [独立审查](../../../crease-census--7ef6--p10/reviews/final.md)

运行 `python census.py examples/pair-conflict.fold`。

## P11 分支文本缓冲区

从任一文本版本分叉，保存会话并重开，按版本查询 Unicode 位置和行列。数据结构使用持久化 AVL 片段树。V3 在保留全部 4,097 个版本根的顺序输入实验中，将末版片段数从 4,096 降至 64，树高从 13 降至 7。 [源码与说明](../../../branch-buffer--7ef6--p11/) · [内存与结构测量](../../../branch-buffer--7ef6--p11/evidence/measure.txt) · [独立审查](../../../branch-buffer--7ef6--p11/reviews/final.md)

运行 `python branch.py demo.json`。

## P12 近词检索树

加载本地词频词表，查询给定编辑半径的近词并查看改动过程，名次相同的词可以成组返回。V3 的 512 个单汉字密集样例中，半径为零时直接精确查找，无需访问树轴点，追踪路径访问全部 512 个轴点且结果一致。 [源码与说明](../../../metric-lexicon--7ef6--p12/) · [密集词表示例](../../../metric-lexicon--7ef6--p12/evidence/v3-dense-raw.json) · [独立审查](../../../metric-lexicon--7ef6--p12/reviews/final.md)

用 Node.js 运行 `node lexicon.mjs query --lexicon examples/studio.tsv --word slp --radius 1 --limit 1 --trace`。

## P13 旋席剧场

在三幕投票中交换相邻座位，安排五位评审向谁借主意。每幕同时结算，意见会留到下一幕。预演可比较换座与按兵不动的后续影响。V3 用独立的 Python 实现比对 424 个合法非空操作前缀，浏览器验证中完成了三个剧本。 [源码与说明](../../../jury-carousel--7ef6--p13/) · [分支验证](../../../jury-carousel--7ef6--p13/evidence/v3-branches.json) · [独立审查](../../../jury-carousel--7ef6--p13/reviews/final.md)

运行 `python -m http.server 8000 --bind 127.0.0.1`，在浏览器打开 `http://127.0.0.1:8000/`。

<img src="../../../jury-carousel--7ef6--p13/evidence/desktop-read-ahead.png" width="720" alt="旋席剧场实录，显示相邻两席交换的分支预演与投票变化">

## P14 铰链灯笼

展开两盏带纹样的灯笼，从面板的邻接边中选取一棵铰链树，再换边改变展开图。V3 在 68 棵终点有重叠的斜面灯笼铰链树上与独立穷举对照，找全了 770 个一步换边可达的无重叠终点。保存编舞后可读回动作。 [源码与说明](../../../hinge-lantern--7ef6--p14/) · [穷举数据](../../../hinge-lantern--7ef6--p14/evidence/v3/clear-exchanges.json) · [独立审查](../../../hinge-lantern--7ef6--p14/reviews/final.md)

运行 `python -m http.server 8014 --bind 127.0.0.1`，在浏览器打开 `http://127.0.0.1:8014/`。

<img src="../../../hinge-lantern--7ef6--p14/evidence/v3/desktop-clear-preview.png" width="720" alt="铰链灯笼实录，显示通过一次换铰链得到的无重叠展开预览">

## P15 影幕曲谱

给纸偶和点光源编排关键帧，用射线与幕面相交计算影子，导出循环 SVG 和定格分镜。V3 在深度快速变化的压力样例中增补 23 个采样点，将投影误差上界从 42.32 像素降到 0.4926 像素。 [源码与说明](../../../umbra-score--7ef6--p15/) · [分镜 SVG](../../../umbra-score--7ef6--p15/demo/contact.svg) · [V3 压力测试](../../../umbra-score--7ef6--p15/evidence/v3-run.txt) · [独立审查](../../../umbra-score--7ef6--p15/reviews/final.md)

运行 `python3 umbra.py render examples/bellwether.json --out build/crossing`，打开生成的 `build/crossing/loop.svg`。

## P16 参考色研习簿

从参考像素画训练色板，锁住强调色、重算、重开色板并迁移到第二张图。V3 增加 Lab 颜色距离与参考图真实像素代表色。在两个原创样例中，切换到 Lab 模式后的平均 ΔE76 分别从 3.984 降到 3.543、从 52.668 降到 51.835，后者的目标图独立量化结果为 9.322。 [源码与说明](../../../palette-apprentice--7ef6--p16/) · [对比图版](../../../palette-apprentice--7ef6--p16/examples/perceptual/distance-plate.png) · [V3 验证](../../../palette-apprentice--7ef6--p16/evidence/v3-verify.txt) · [独立审查](../../../palette-apprentice--7ef6--p16/reviews/final.md)

用 `python -m pip install -r requirements.txt` 安装依赖，运行 `python demo.py --output demo-output`。
