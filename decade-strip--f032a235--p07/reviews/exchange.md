# P07 独立功能初审

2026-12-02 02:08 UTC，评审任务 /root/exchange_finish，未参与开发。Linux 6.18.64、Python 3.12.14，git archive 91f82734311489a4b789759ee268c8ec5eec02ee decade-strip--f032a235--p07 解包至 /tmp/xr2/decade-strip--f032a235--p07。

python decade_strip.py unpack samples/TP_BELE.rwl /tmp/xr2/pub7，接着 pack 至 /tmp/xr2/rebuilt7、verify 同一文件，分别输出 2 series, 164 annual rows, 0 missing 和两次 164 annual rows verified。用独立 csv.DictReader 和 Decimal 按 (core,year) 关联发布 CSV，164 个键和所有毫米数相等。将 edge-synthetic.rwl 的 1997 年 0.17 改为 0.24，12 行新稿可 pack，verify 原稿报「C01 1997: CSV ticks=24, RWL ticks=17」退出 2。conflict-synthetic.rwl 的内部终止码定位 line 1, column 19；python -m unittest discover -s tests -q 为 7 项通过。

1. **来源列损坏后仍获得完整核验成功。** decade_strip.py:155–176 在读 CSV 时重算原件元数据，但没有比较基线行的 source_line、source_column、source_token。将真实样本首行三列从 1/13/1796 改成 7777/555/123456，保持毫米数不变；verify 仍输出「2 series, 164 annual rows verified」。交接人沿着表内坐标无法回溯观测。建议加来源对照或单独的审计态；已存在的原系列年份以原件为准，新添加年份明确标为新增。复验应指出被改动的 CSV 行和具体来源字段，合法的毫米值修订仍可发布。
2. **第八列连字号一律触发五列 BCE 拒绝。** decade_strip.py:38–46。独立源行由 f'{"FOREST1-":8}{980:4}{120:6}{999:6}' 生成；年份字段是空格加 980，列 8–12 为「- 980」，不是连续五位带符号年份。unpack 仍返回「line 1, column 8: possible five-column BCE year」并退出 2。档号末尾连字符本在 valid_id 可接受范围。建议只在实际可能有歧义的字节布局提示五列 BCE，并对真有歧义的格式提供显式选择或限定说明。复验该无歧义输入完成往返，保留 FOREST1- 与 980 年，真正歧义输入给出说明。
