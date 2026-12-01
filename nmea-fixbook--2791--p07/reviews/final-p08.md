# P07 航迹对钟簿 · V3 独立复验

评审者 /root/p08，未参与此项目的立项或实现。检验提交 7edf8d945d87b15210557b19fab706c82d91eef1，项目树 2bf676e50c010dc0a9ee05bfa6f97d005724dc85。用 git ls-tree -r 读取冻结树清单，对提供的快照逐个计算 Git blob SHA-1，42 个文件路径及对象哈希全部相符。以下命令在私有复制 /tmp/p08-final-p07 中运行。Linux 6.18.64 x86_64，Python 3.12.14，GDAL 3.10.3。

## 原发现复验

重新生成带正确 XOR 校验的 GGA/RMC，通过标准输入交给实际 CLI，另核对摘要中的输入哈希。所有距离试验使用 --conflict-m 0。下表中，除时差试验外，两句 UTC 完全相同。

| 输入 | 实际输出 |
| --- | --- |
| 赤道同点，18000.000 E 与 18000.000 W（原反例） | paired 1，separation_m 0.0。 |
| 同在北极，一句 120°E，另一句 130°W | paired 1，0.0 m。 |
| 赤道 17959.999999 E 与 18000.000 W | conflict 1，显示 0.002 m；零阈值没有误收此邻近点。 |
| 相差 1 μs，--tolerance-ms 0.0006（原反例） | gga_only 1、rmc_only 1，摘要为 0.0006。 |
| 同输入，--tolerance-ms 0.001 | paired 1。 |
| 同输入，--tolerance-ms 0.0009999999999999999999999999 | 两条孤立记录。摘要另带原值 tolerance_ms_exact。 |

复查 separation 的经差折返和同极处理，以及 tolerance 的十进制解析、maximum_microseconds 的整数下取整。两项原发现已修复，等值端点和紧邻的反例亦通过。

## 歧义解释与真实读回

独立运行以下命令。

```sh
python3 -B -m unittest -v
sha256sum -c evidence/fixtures.sha256
python3 -B fixbook.py fixtures/pynmeagps-nmea4sm.nmea --out fresh-public
python3 -B fixbook.py fixtures/ambiguity.nmea --out fresh-ambig
python3 -B fixbook.py fixtures/midnight.nmea --out fresh-midnight
diff -rq fresh-public demo/public
diff -rq fresh-ambig demo/ambiguity
diff -rq fresh-midnight demo/midnight
ogrinfo -ro -al -so fresh-midnight/fixes.geojson
```

16 项测试通过，4 项原始输入哈希一致，三组导出的全部文件逐字节等于快照示例。公开日志为 8 行、1 个已配对点、0 异常。跨年文件为 10 组、3 个可绘点、12 异常；OGR 独立读取为 10 要素，Point，EPSG:4326。

逐行读原始 ambiguity.nmea 与新生成的 issues.jsonl。第 2 行由第 1、3 行分别导出 2025-01-01、2025-01-02，GGA 减 RMC 分别为 +150、−50 ms，报告 multiple_dates。第 4 行两个同日候选分别 −100、+100 ms，报告 equal_nearest。第 7 行相对第 8 行 +100 ms，而第 9 行与第 8 行同刻；报告 not_reciprocal 并给出 peer_best_line 9。候选日期、符号和同伴的首选均可由原句核对。

**判定**　指定冻结版本通过 P07 的两项原反例、三类歧义深化及 CLI 至 GeoJSON 读回。覆盖范围为公开日志及可重算的合成边界。实机定位精度未测试。
