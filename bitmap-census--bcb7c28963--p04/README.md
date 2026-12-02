# Bitmap Census · 倒排集合交集实验

四个分片各有 2,048 个文档 ID。如果一次只用 64 个 ID 去查，这四片该存成数组还是位图？在五组配对的分散数据上，把数组阈值从 4,096 降到 1,024，索引从 **16,465 B 增至 32,849 B**。散点查询的逻辑载荷读取量中位数从 **1,520 B 降至 192 B**。换成同规模对手集合后，两种布局的读量次序翻转。

Python 3.10+，只用标准库。切到本项目目录即可运行。

## 对自己的两个集合计数

~~~sh
printf '3\n8\n65536\n65536\n' > /tmp/census-left.txt
printf '3\n4\n65536\n' > /tmp/census-right.txt
python3 cli.py build /tmp/census-left.txt /tmp/left.bcn --universe 65537
python3 cli.py build /tmp/census-right.txt /tmp/right.bcn --universe 65537
python3 cli.py check /tmp/left.bcn
python3 cli.py query /tmp/left.bcn /tmp/right.bcn
python3 cli.py query /tmp/left.bcn /tmp/right.bcn --chunk 1
~~~

两次计数分别应为 2 和 1。输入文件每行一个十进制整数，自动去重，ID 必须位于半开区间 [0, universe)。全局索引可选 --layout array 或 --layout bitset；默认 hybrid。改变 --threshold 能切换容器。两个查询文件须共享论域和布局；混合索引允许左右阈值不同。构建命令写入指定输出路径。空集合和 0 到 4,294,967,295 的 ID 可表示。全域位集占用约 universe/8 字节，构建数据需能放入内存。

查询以只读 mmap 打开文件，读取目录，按键直接取得载荷视图；--chunk 指定高 16 位键。普通查询假设输入文件由构建器生成，并检查结构。check 额外扫描有序性、声明基数和越界位，没有加密校验。BCN1 为项目自定义格式。

## 复现实验

~~~sh
python3 -B test_census.py
python3 -B experiment.py --out /tmp/census-results --repeats 5
~~~

从结果目录查看 [逐配置原始数据](evidence/samples.csv)、[主检验逐种子效应](evidence/primary.csv)、[所有并列最小读量阈值](evidence/thresholds.csv) 和 [实验环境与判定](evidence/summary.json)。[研究报告](docs/research.md) 解释基线、测量口径、反例和已知边界。[测试记录](evidence/tests.txt) 包含独立工作量手算、损坏输入与 CLI 路径。[阶段记录](docs/stages.md) 区分作者验证与独立评审。

### 稀疏目录与阈值翻转

运行 `python3 -B sparse_queries.py sparse.csv` 可以复核后续的 48 组对照。固定索引有 128 个分片，查询有 16 个。两个阈值在没有共享分片时都读 0 个载荷字节，依然需要定位目录。四片相交、针在连续数据之内时，T1024 与 T4096 分别读 192 和 1,672 字节；将针移到各片数据上界以外而保持查询基数不变，两者分别读 192 和 96 字节。这个翻转限定了主实验的推广范围。逐次用时另存于 [timings.csv](evidence/timings.csv)，新实验的目录尺寸、实际命中和读取量见 [sparse_queries.csv](evidence/sparse_queries.csv)。

## 独立评审与交付记录

[独立评审与修复复验](docs/reviews/README.md) · [运行版本及证据摘要](project.json) · [同批作品与验收](../_lab/batches/20261202-bcb7c28963/report.md)
