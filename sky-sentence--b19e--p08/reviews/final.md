# P08 独立终验

评审 /root/p07，未参与 P08 设计、实现和修改。测试对象为 git archive 解出的 83195ba682e5c37c94b66cb66e381dd360e68df6，环境 Linux x86_64、CPython 3.12.14。阅读原独立审查、变更记录、两份解析/重组源码及标签测试。使用独立的标准输入驱动和 JSON 读取器验证。

## V1 问题复验

原报告的两条有效 GPGSV 句按原顺序传给 `python3 sky_sentence.py --strict -`。实得退出 1，第一期 partial 且 missing=[2]，第二期 complete，唯一 SV 为 22。单独重复原第一句两次作为对照，前后两期均为 ambiguous 并含 uncertain_boundary，第一期额外保留 same_first_payload。原发现关闭。

## 多接收机与校验

对 examples/tagged.nmea 每行独立用 reduce(xor, bytes, 0) 校验 TAG 及句体的两位十六进制值，8 个均一致。保留每台设备自身的页序，枚举 east 两页和 west 两页交错的全部 6 种顺序，再分别通过 talker 与 shared-pages 运行。12 次严格模式均退出 0，各生成两份完整快照：east 的 SV 为 [5,6]，west 为 [35,36]。每页报告的标签原文和输入行号都回指正确字节。

将 east 第二页的标签从 east 改为 fast 而保留原校验值，以及只把同一行的句体校验值改为 00，分别插入两份新日志，随后再发送原来正确的一页。在两个独立试验中得到 tag_checksum_mismatch 和 checksum_mismatch，严格模式各返回 1；各自的 5 行里接纳 4 行、拒收 1 行、还原 2 份完整快照。这项协议校验算法是逐字节 XOR。

## 完整工作流与证据

```sh
python3 -m unittest discover -s tests -v
python3 evidence/probe.py
python3 sky_sentence.py --strict examples/interleaved.log > interleaved.jsonl
python3 sky_sentence.py --grouping shared-pages examples/trimble-alloy.nmea > trimble.jsonl
python3 sky_sentence.py --strict examples/tagged.nmea > tagged.jsonl
cmp interleaved.jsonl evidence/v1-interleaved.jsonl
cmp trimble.jsonl evidence/v1-trimble.jsonl
cmp tagged.jsonl evidence/v3-tagged.jsonl
```

19 项测试通过，三次保存并重开的文件和固定证据逐字节一致。真实厂商公开的八条示例独立核算为前七条通过，第八条 wire=11、computed=55，保留的 22 条观测没有用于虚构第八页。仅在临时输入中把第八条的校验改为 55 后，严格运行成功，恢复一份含 25 颗卫星的完整快照。多设备输入为合成交错工况，厂商报文为公布示例。

**判定：通过。** 原 V1 问题有针对性修复，并保留同头部歧义防护；V3 的新增来源隔离、双层校验与原始证据可通过公开 CLI 重现。范围限于文档支持的 TAG 字段和 GSV 分组规则。
