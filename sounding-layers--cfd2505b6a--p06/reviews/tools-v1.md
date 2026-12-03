# 探空逆温簿 · V1 独立工具评审

任务 P06，批次 20261202-cfd2505b6a。冻结提交 447c32d2b9e0c31f0af6b66e2a35da057a5cfeba。评审者 review_tools，未参与实现。用提交中 Git blob 建立临时目录，Linux x86_64、Python 3.12.14。

## 观测与输出

```sh
python -B tests/test_sounding.py
python sounding.py --format json > audit.json
python sounding.py --hour 0 --plot profile.svg --plot-top 3000 > table.txt
cmp profile.svg examples/fairbanks-00.svg
python - <<'PY'
import gzip,zipfile
from pathlib import Path
b=Path('data/fairbanks-20000101.txt').read_bytes()
Path('test.gz').write_bytes(gzip.compress(b))
with zipfile.ZipFile('test.zip','w') as z: z.writestr('a.txt',b)
PY
python sounding.py test.gz --format csv > gz.csv
python sounding.py test.zip --format csv > zip.csv
cmp gz.csv zip.csv
cmp gz.csv examples/layers.csv
```

8 项测试通过，含缺测、旗位、等温、倒序、阈值、计数、归档输入与绘图。Fairbanks 的 00 / 12 UTC 测次分别有 157 / 176 个观测层、12 / 9 个合格逆温层。00 UTC 的首层在源行 2–8，从 135 至 572 m，温度 −46.2 至 −26.8 °C，厚度 437 m、升温 19.4 °C；第 9 行降温。12 UTC 的首层在 160–162 行，厚度 105 m、升温 3.4 °C，第 163 行等温。两个压缩输入的 CSV 与项目成品逐字节相同，单次 SVG 也相同。NOAA IGRA 源格式、地表旗和严格逐行分段支持回查；用论文中允许薄夹层的算法或 NOAA 近地参数作对照时，端点定义不同。此次核验使用已归档原始观测，未对整站历年测量或仪器精度作复测。

## 需修复的原档保全问题

仅在临时目录内复制数据后操作。用另一个文件名硬链接到同一份副本，再将该名字作为图输出。

```sh
cp data/fairbanks-20000101.txt raw.txt
ln raw.txt as-plot.svg
python sounding.py raw.txt --hour 0 --plot as-plot.svg > out.txt
head -c 70 raw.txt
```

命令退出 0，raw.txt 首字节变成 `<svg xmlns=`，原始观测被覆盖。路径名解析无法发现同一 inode 的硬链接；直接写既有图还可能留下部分内容。建议识别同一文件并在同目录临时完成图后替换。复验应确认失败或成功时源档哈希始终保持一致。V1 的常规分析及图表通过，源档保护需修复。
