# P11 可交换词堆 · V1 独立审查

独立评审 systems · 2026-12-03 · 冻结提交 `0c73db2911f57f36f264055c859d36cbd3bd7aee`。以下实验使用冻结文件的临时副本，Python 3.12.14。

## 结论

本次核验通过。程序给出的四层正规形、正反证书以及正证书的最少相邻交换次数均与独立对照吻合。

## 实际运行

- 在项目目录运行 `python -B checks/small_oracle.py` 和 `python -B checks/acceptance.py`，两者均退出 0。117,128 个词对中有 2,768 个等价。24,000 事件分块样本以 12,000 条移动表示 144,000,000 步。打乱的 12,000 种相依活动生成了两个字母的反证。十份被修改的报告均遭拒绝。
- 自建文件 `{"left":["同","異","同","終"],"right":["同","同","異","終"],"independent":[["同","異"],["異","陌"]]}`，依次执行 `python -B trace.py compare case.json -o result.json`、`python -B trace.py verify case.json result.json` 和 `python -B trace.py walk case.json result.json --limit 1`。跨进程校验成功。复演给出下标 1 的邻位“異、同”，一步到达右词。未出现的“陌”对结果没有影响。
- 扩展探针使用 Python Random(711)，八种标签、长度 35；每组从随机原词出发，尝试 200 次合法邻交换，半数样本另交换随机两处。直接比较每个相依字母对和每个单字的完整投影，并按同字出现次序配对、逐对计数原位置逆序数。600 对词有 382 对等价、218 对不等价。全部裁决吻合，382 次返回的交换总数均等于独立逆序计数。

## 依据和范围

Sage 官方例子给出 `b*a*d*a*c*b` 的分层 `(b,a*d,a,b*c)`，本项目用 `examples/sage.json` 实际重现相同四层。Viennot 的章节以堆演示词的交换，Abbes 讨论轨迹及 clique 正规形，均与固定独立关系的模型对应。该审查覆盖有限词、静态关系及 JSON 证书，教学效果仍缺少课堂观察。[Sage](https://doc.sagemath.org/html/en/reference/monoids/sage/monoids/trace_monoid.html) · [Viennot](https://viennot.org/abjc2-ch1.html) · [Abbes](https://fi.episciences.org/10136/pdf)
