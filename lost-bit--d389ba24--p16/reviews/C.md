# P16 Lost Bit 独立评审 C

被审版本 V1，冻结提交 `3514cfd02ef8c3b0f301d90022ed77d75adcca0b`，批次 20261201-d389ba24。评审任务 `/root/review_c`，未参与实现或修正。Linux、CPython 3.12.14。在冻结交接时复制项目至临时目录，命令从项目副本根目录执行。

审阅 vt.py、独立枚举 oracle 与现成证书。从 CLI 尝试枚举编解码、手工核签及篡改，检查未调用解码器的验证器和词典序表。环境为 Python 标准库。

```sh
python -B -m unittest -v
python -B oracle.py > /tmp/reviewc/oracle-actual.txt
cmp /tmp/reviewc/oracle-actual.txt evidence/v0.txt
python -B vt.py size 7 2
python -B vt.py encode 7 2 3
python -B vt.py rank 7 2 0011110
python -B vt.py decode 7 2 001110
```

五项测试通过，n≤11 枚举原始输出与交付逐字节相同。n=7 的第 2 类有 16 个字，序号 3 为 0011110，回读序号仍为 3。从该原字单独手算，1 的位次 3+4+5+6=18≡2 (mod 8)。删除 3、4、5、6 中的任一位都得 001110，其位置加权和为 3+4+5=12，缺额 6，重量 3。因此手工写以下证书（无须调用 decode），verify 返回 true。

```json
{"format":"lost-bit/1","n":7,"a":2,"received":"001110","codeword":"0011110","deleted_bit":"1","first_position":3,"last_position":6,"received_moment":12,"deficiency":6,"weight":3}
```

将上述内容写入 `/tmp/reviewc/hand.json` 后，执行 `python -B vt.py verify /tmp/reviewc/hand.json`。把首端缩为 4 会遗漏等价位置；把 a 改成 3 与原字矛盾；把 weight 改成布尔值会破坏算术见证。三种逐次篡改均被拒绝。独立对照 `decode 7 3 001110` 却能得到另一份自洽证书，原字 0011101、等价区间仅 [7,7]。这展示了 README 中可信 n、a、接收字来自调用方的前提，verify 只检验证书内部。在主流程上未发现阻塞。建议 /root/p16 在自动化示例展示如何与收据外已知的参数相配对。 [交付示例](../evidence/example.json)
