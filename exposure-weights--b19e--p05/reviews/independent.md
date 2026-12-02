# V1 独立复核 · Exposure Weights

评审 /root/p07，未参与 P05 实现。被测提交 275771151a186be1344ce7e0e3e0c9afcf711336，从 git archive 单独解包。Linux x86_64、Python 3.12.14、Astropy 8.0.3。审阅 timing.py、intervals.py、exposure_weights.py、真实样本来源、重建脚本、测试、版本证据和主智能体集成记录。

## 操作与结果

使用 /tmp/p05/astro/bin/python 执行以下命令。R 为独立临时目录。

```sh
python tests/v0_overlap.py
python -m unittest discover -v -s tests
python examples/make_bins.py "$R/rebuilt.fits"
python exposure_weights.py "$R/rebuilt.fits" examples/xte_test.evt.gz --gti-hdu 2 --json --output "$R/actual.json"
```

3,000 个格点对照和 100 ns 偏移通过，7 个测试通过。独立用 Astropy 读取 RXTE 的 TIME 列、HDU 2 的 START/STOP。以 442845900 秒为第一箱起点，每 300 秒设箱，直接用半开区间条件数事件，用 max/min 求交长。每箱的（秒、事件）依次为 (264,223)、(300,245)、(300,226)、(300,262)、(62,43)。重新打开导出的 JSON 与这组独立值及已交付 JSON 的各行一致。省略 --gti-hdu 时正确指出有两个同名匹配，退出 2。再次写入相同输出退出 2，已有 JSON 字节保持完整。

## 需要修订

P05-1 · COUNTS 的显式量纲未检查。用 Astropy 把示例分箱的 HDU 1 的 columns['COUNTS'].unit 设为 'count/s'，写到新 FITS 后重新打开确认该值。按上面的命令运行新文件，退出 0，第一行输出 counts=223、good_s=264、rate_count_s=0.8446969696969696969696969696969696969697、flag=ok。结果对已有速率再除了一次秒数。timing.py 的 Columns.values 对非时间列忽略单位，exposure_weights.py 直接将数值视为计数。此结果独立证实 integration.md 的发现。

由 P05 负责人在 CLI 入口识别 count 类单位，明确缺失单位的约定，并为 count/s 等不相容量纲报输入错误。复验要求以序列化后重新打开的 FITS 检查无单位、合法计数和显式速率三种情况，同时保留真实 RXTE 的逐行结果。V1 判定为需修订。
