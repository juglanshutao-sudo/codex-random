# 迭代实录

## V0 · 分母与断链实验，2026-12-02

先用四名选手的手算累计秒数检查两个假设。只用终点编号合并，编号 31 被合计 11 次，中位数 16 秒；完整路线第 1 段实际为 10、10、16 秒，中位数 10。略过缺卡会让 C 的 16→49 产生虚构的 33 秒，实际第 2、3 段都缺资料，第 4 段可恢复 16 秒。阈值是各条件与手算完全相等，且无任何跨缺口的用时。试验通过，选择完整有序路线与位置键，保留前一规定点的空值。这个试验单独比较分段可观测性，V1 另以整场官方 OK 状态筛选排名。

```sh
python3 -B evidence/v0_probe.py
```

## V1 · 从原始文件到训练表，2026-12-02

把实验接入 IOF 3.0 XML，识别命名空间、个人/接力、赛次、课程、缺卡、额外打卡、DNS/DNF。新增按排名资格和位置计算中位数、竞赛秩、分母、慢于中位数的秒数及原始记录位置，输出 UTF-8 CSV 或精确十进制 JSON。样例包含两叉线、两个组别、紧挨的重复编号、并列、漏卡、额外打卡以及未参赛和未完赛。37 行示例表由真实 CLI 生成。

验收用时与手算的五段完全一致，缺卡相邻两段均为空，同号不同叉线和组别的分母各为 1，错误输入的退出码为 2 并保留原输出。10 个自动化测试通过。官方例 1 保留额外打卡原始次序，例 2 接力拒绝，例 3 检出超出总时间的两个打卡，例 4 仅有总成绩。测试记录和 SHA-256 见 [official-results.txt](evidence/official-results.txt)。

```sh
python3 -B -m unittest discover -v
# 从官方 examples 目录下载 ResultList1.xml 至 ResultList4.xml 后执行
python3 -B evidence/check_official.py /path/to/ResultList{1,2,3,4}.xml
```

四个样例均可从 [IOF 官方 examples](https://github.com/international-orienteering-federation/datastandard-v3/tree/master/examples) 获取。它们是规范示例，不能估算不同厂商或真实赛事中问题的发生率。V1 尚未利用起终时间检验可能调整过的公开总成绩；实际训练查找偏慢赛段仍需在导出表中手动筛选。

## V2 · 处置主办方作废和待发成绩，2026-12-02

独立复核在 V1 提交 `3664957d3201d3b7c48babe495db02782c53a506` 找到两个可复现问题。Class/Status 或本赛次 RaceClass/Status 作废时，101 号第 4 段仍为 3/3；在合法的 PersonResult 尾部加入一个没有 Result 的报名人时，整个导出退出 2。

依据 IOF 的 EventClassStatus、RaceClassStatus 和 PersonResult 定义修复。作废的 30 秒仍在原行，名次/中位数为空、分母为 0，分别标明 class_invalidated 和 race_excluded；用同组另一赛次作废验证隔离。无成绩者新增第 38 行 result_pending，其余 37 行照常发布。回归包含 Invalidated、InvalidatedNoFee、个别赛次以及待发成绩；12 项测试通过。

## V3 · 教练筛查与终点时钟，2026-12-02

增加可直接按选手交付的中文复盘。每个分组先计算完整的名次与中位数，再对每人去掉自己一次，计算其他有效完赛者的中位数。一组只需一次排序，从有序表跳过该选手的索引即可取得两个中位位置；并列值可互换。CSV/JSON 保留两套口径。文本按慢于对手的秒数降序展示达标段、人数与对应原始行，同时列出缺卡、作废、人数不足等排除原因。阈值可调，姓名或号码重复时按来源和赛次分别成篇。101 号的 30 秒段按全组口径慢 14 秒，按两位对手口径慢 17 秒。[可读复盘](examples/coach-101.txt)

另修订终点定义。IOF 将 SplitTime/Time 定为从出发经过的秒数，Result/Time 是公告成绩；配对的起终时钟可以分辨实际用时。用跨日、跨时区、带 0.1 微秒分量的夹具模拟公布总分 70 秒、时钟经过 90.0000002 秒，最后规定点打卡于 80 秒。现在终段记 10.0000002 秒并公开两个来源。未给总分而有时钟、偏移信息不匹配的情况均有回归。

独立的慢速枚举程序每次真实调用 XML→JSON CLI，并对每条记录重新构造“其他所有人”列表，以 Python statistics.median 核对。相同输入／分支／位置和 5 秒阈值，比较包含本人和剔除本人的基准。三组种子（13、71、113），每组 2、3、4、9、32 人，每人五段，共 750 段（其中 661 段有同速对手）。分母、中位数、差值与枚举的误差均为零。若把全组中位数误用为“其他人”的基准，在本合成集会少标 24 段、多标 0 段；这组数字不估计真实赛事误差率，两套口径本身都可合法使用。[逐条件原始结果](evidence/peer-oracle-results.txt) · [独立枚举命令](evidence/peer_oracle.py)

```sh
python3 -B -m unittest discover -v
python3 -B evidence/v0_probe.py
python3 -B evidence/peer_oracle.py
python3 -B forkleg.py examples/pine-loop.xml --runner 101 --format coach
```

15 个回归通过，四个 IOF 规范样例按 V1 的预期重新验证。遗留界限包括无法识别导出软件省略的打卡位置、未分辨本地夏令时重叠，以及来源里无成绩单号时必须按 XML 位置核对。程序不从慢段推断失误原因，教练仍需结合选手路线选择。
