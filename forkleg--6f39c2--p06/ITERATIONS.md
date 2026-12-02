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
