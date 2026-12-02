# 阶段记录

## V0 · 时间从哪里来

最容易误读的情况是一个词既指向父项又有前项。原创 harbor.eaf 把后一词放在其前项之前，再增加一层词义。独立脚本沿父引用求根，单独读取前项。成功条件是找出三节点路径、正确时段和同层前项。实测 g2 → w2 → u1，两个端点为 1250、3120 毫秒，w2 的前项为 w1。此时尚无通用输入、错误保全或报告格式。[探针](evidence/v0.py) · [结果](evidence/v0.json)

## V1 · 从语料到核对表

新增单文件 CLI、全档索引、按层筛选、原文与时间单位保全、来源路径和异常报告。用同父前项链证明顺序，并对丢失、歧义和循环分别标记。报告可原子写盘，严格模式返回可用于脚本的质量状态。验收以词义层仍能追到未选择的父层、无法解析的行保留和 TSV/JSON 可重新读取为准。2026-12-01 首轮 12 项回归全部通过，2026-12-02 重跑。覆盖双引用、源序与时序、未赋值端点、逆区间、环、错误层名、帧单位、多行文本和失败时保全输出。[回归](test_relay.py) · [结果](evidence/v1-tests.txt)

公开档使用 pympi 仓库提交 e9eccc4ec37a142f1d0d643f74fa12d342a95c8f 的 sample_3.0.eaf。该文档有 6 个含注释的层。完整导出 8,778 行，其中 1,965 行包含未赋值端点。a6784 沿 a2395 到达 a1，对应 ts2 和 ts19，得到 2000–5000 毫秒。端点缺失是该合法 EAF 中的事实。另用 lxml 和官方 3.0 XSD 分别验证原创 harbor.eaf 与公共测试档，两份均通过。interrupted.eaf 刻意构造断链以测试恢复策略。[公共输入](https://raw.githubusercontent.com/dopefishh/pympi/e9eccc4ec37a142f1d0d643f74fa12d342a95c8f/test/sample_3.0.eaf) · [汇总](evidence/public-sample.json)

下载一次即可离线重跑，原文未随项目再分发。

~~~sh
curl -fsSL https://raw.githubusercontent.com/dopefishh/pympi/e9eccc4ec37a142f1d0d643f74fa12d342a95c8f/test/sample_3.0.eaf -o /tmp/relay-sample.eaf
python -B evidence/check_public.py /tmp/relay-sample.eaf
python -B tier_relay.py /tmp/relay-sample.eaf --sort time --format json -o /tmp/relay-sample.json
~~~

V1 送审时保留两个深化问题。第一，用户面对大型语料时，能否只输出需要检查的异常并汇总到具体层与时槽？第二，极深引用链的输出可能因逐行包含整条路径而显著增大，需由真实压力试验确定影响。独立评审、修订与远端核验由后续阶段记录。

## V2 · XML Schema 标识符空白

独立评审发现合法的带空白 IDREF 在导出时失链。按 EAF 3.0 的 ID/IDREF 属性移除 XML 外围空白，保留 TIER_ID、PARENT_REF 及自由文本的 xsd:string 原义。带空白的时间槽及上层标注在 --strict 下正确还原，原测试继续通过。

## V3 · 从全篇报警定位到原层与原行

新增 quality 输出，在各层独立计行，给每种问题留第一条可查的根链见证。公开样本各层受影响数之和与逐行导出的 1,965 完全相同；同一行有多种问题时只计一个受影响行。输出不含注释正文，可作为修订工单使用。
