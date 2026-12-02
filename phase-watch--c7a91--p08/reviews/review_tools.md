# 独立工具评审 · 变星观测空档图

项目 `20261202-c7a91-P08`，负责人 `/root/p08`，独立任务 `/root/review_tools`。代码对象 `8fb7a900b4413871020809100240826d76bdf27a`，以 `git diff --exit-code 8fb7a90 -- <项目目录>` 确认。审阅 `extended.py`、`phase_math.py`、`phase_watch.py`、`chart.py`，对照公开格式说明及巡天源表。

## 实际复现

```sh
python -m unittest discover -s tests -v
python phase_watch.py examples/sesar-1013184.txt --target 'S82 1013184' --basis JD --epoch 2453640.791375469104 --period 0.614318300907 --bands SU,SG,SR,SI,SZ --out "$tmp/stripe"
diff -qr evidence/stripe82 "$tmp/stripe"
```

8 项测试通过，README 命令的 SVG、TSV 和 JSON 逐字节相同。省略 `--bands` 时工具按字母序排列，相同统计仍成立。用 `examples/extract_sesar.py` 的临时副本重读本机缓存的两个固定公开表归档 `/tmp/p08-rr1.tar.gz` 和 `/tmp/p08-rr2.gz`，两者通过固定 SHA-256 核验，60 次访问重建出与 `examples/sesar-1013184.txt` 逐字节相同的 291 条记录。周期 0.614318300907 日和历元 JD 2453640.791375469104 都得到复核。[Sesar et al. 巡天原表镜像](https://github.com/astroML/astroML-data/tree/869ca28294159d4c6302c1e63b9402bd54abf29f/datasets/S82_RRLyr)

另写独立计算直接读取归档的 `table1/1013184.dat`。每个相位用分数计算，枚举所有点对的正向相位差，对每个起点求最小正差，再在起点间取最大值。SU、SG、SR、SI、SZ 分别得到 53、60、60、60、58 条，全部与输出相符。SU 宽度精确为 39586656043/614318300907 周，即 57.00478470192 分钟，其余四带均为 38713264627/614318300907 周，即 55.74710106288 分钟。本项验证的是历史数据的采样空档；实际可见性不在项目范围。

## 需要修正

**中优先级：EXCEL 时间可能被静默改写。** `extended.py:25` 删除完整时间字符串中的全部句点以容许 a.m./p.m.，因此还会重写数值部分。建立 UTF-8 文件：

```text
#TYPE=Extended
#DATE=EXCEL
#DELIM=comma
X,01/01/2000 12:00:0.5 p.m.,13.2,0.01,V,NO,STD,na,na,na,na,na,na,na,na
```

执行 `python phase_watch.py sample.txt --target X --basis JD --epoch 2451545 --period 1 --out fresh`。V1 返回 0，并写入与 `12:00:05 p.m.` 完全一样的相位 1/17280，即整整 5 秒。另将日期改为 2 月 30 日时能正确返回 2 并指出第 4 行。AAVSO 的公开 EXCEL 例子采用整数秒与带点上午/下午后缀。建议仅规范化后缀，严格拒绝不支持的分数秒，或按精确分数支持后再折相。复测原输入、合法五秒、带点和无点后缀、月份中间有小数点的无效输入；不得把不同时间静默折到同一相位。[AAVSO Extended v1.2](https://archive.aavso.org/aavso-extended-file-format/)

结论为实测星历、圆周最大间隔和导出文件已独立复现；EXCEL 时间转换需修正和复测后再用于混合来源报告。
