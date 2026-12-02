# V1 独立审查

审查者 `/root/p14`。从 Git 对象 `db3b70f680fa6ad61581f6cae91ce053020d0b0c` 用 git archive 解出 P08 后，在独立目录用 Python 3.12 运行。阅读两份实现和测试，逐句对照 Trimble 在线示例的八条记录、GPSD 仰角/方位规定并检查项目来源记录。

```sh
python3 -m unittest discover -s tests -q
python3 sky_sentence.py --strict examples/interleaved.log > /tmp/b19e-p14-review08/interleaved.jsonl
cmp /tmp/b19e-p14-review08/interleaved.jsonl evidence/v1-interleaved.jsonl
python3 sky_sentence.py --grouping shared-pages examples/trimble-alloy.nmea > /tmp/b19e-p14-review08/trimble.jsonl
cmp /tmp/b19e-p14-review08/trimble.jsonl evidence/v1-trimble.jsonl
```

14 项通过。两份新导出与对应的 V1 证据逐字节一致。另用 Python 的 reduce(xor,body) 重算原厂八条校验并在内存替换，送入 `python3 sky_sentence.py --strict --grouping shared-pages -`，退出 0，完整快照 25 项；原文的末页校验错误确实不能当作可信数据。在标准输入送入 1025 个 Z 再跟有效单页，返回 1，依次产生 diagnostic、episode、summary，读流可恢复。

## 需要修复 · 自证独立的新周期被标为歧义

把以下两行按原样送入 `python3 sky_sentence.py --strict -`。已实测两行 XOR 正确。

```text
$GPGSV,2,1,02,01,12,100,45*4A
$GPGSV,1,1,01,22,44,144,41*4C
```

第一周期声明两页两星，只收到首页。下一行声明一页一星，唯一观测和全部页号齐全。两条声明的总页数、总星数均不同。当前 first_page 分支只看前一周期还有没有缺页，给两份报告都加 uncertain_boundary，第二份 snapshot 也变成 null。源代码在非首页的 header_change 分支已经区分不同头部。仪器切换可见星数且前一扫描有掉页时，下一份自足的完整观察会被压掉。

**判定**：需修正后复验。预期这一对输出 partial (missing [2]) 与 complete (SV 22)，整体 strict 仍返回 1，因为第一期残缺。相同头部重复首页的既有歧义保护应有回归验证。
