# TilePatch · 可寻址的 16 位无损栅格归档

地形图上，一个突然跳高的像元会迫使整组差值使用更多位。TilePatch 在每个瓦片内计算三个预测器的实际写入成本，给少量大差值另存位置和高位。归档读取器可以独立校验和解开与查询矩形相交的瓦片。

**在预登记的 15 组配对试验中，TilePatch 比同尺寸瓦片 zlib 的完整文件小 38.1%（中位数，范围 14.7% 至 47.1%），达到预设的 10% 阈值。** 若给 zlib 同样的预测能力，优势缩至 6.3%。在 5% 脉冲异常的分组，预测后 zlib 已领先。结论只覆盖这里的五个合成底图和指定参数。[预登记方案](PROTOCOL.md) · [逐图原始记录](evidence/run/sizes.csv)

## 直接使用

需要 Python 3.9 或以上。核心工具和合成研究只使用标准库。从本项目目录执行：

```sh
python tilepatch.py pack examples/ridge.csv /tmp/ridge.tpa --tile 16
python tilepatch.py info /tmp/ridge.tpa
python tilepatch.py read /tmp/ridge.tpa /tmp/cut.csv --window 12 13 22 21
python tilepatch.py read /tmp/ridge.tpa /tmp/full.csv
python verify.py
```

输入 CSV 每行对应从上到下的一行像元，无表头。默认接受 0 至 65535；输入有符号高程时使用 `--signed` 接受 −32768 至 32767。窗口依次给出左、上、右、下，右下边界为开区间。瓦片边长可设为 1 至 128。示例图有 44 列、37 行，归档为 1,730 字节。示例窗口跨四片，读取 1,103 字节，其中 127 字节是头部和目录。每次 CLI 调用打印实际读取的字节与块数。输出写入临时文件后原子替换。[示例输入](examples/ridge.csv) · [归档](examples/ridge.tpa) · [预期窗口](examples/window.csv)

### Python 接口

```python
from tilepatch import Archive

with open("examples/ridge.tpa", "rb", buffering=0) as f:
    a = Archive(f)
    cut = a.read(12, 13, 22, 21)
    print(cut[0], a.tiles_read, a.bytes_read)
```

复用同一文件对象时只读取一次目录；计数器在对象生命周期内累计。实验用未缓冲的普通文件逐次冷打开。读取量是程序向文件请求并收到的字节数；操作系统缓存、介质扇区、对象存储请求费用均未测量。

## 实验与反例

```sh
python experiment.py --out /tmp/tilepatch-synthetic
python experiment.py --out /tmp/tilepatch-all --with-dem
python -m unittest -v
```

第一条命令逐图存储、重新打开并还原全部数据，以及每个归档的四个窗口。第二条还需 NumPy、Matplotlib 和记录中指定哈希的 Jacksboro DEM，源样本可从 Matplotlib 3.10.8 安装包取得。每个输出目录包括完整文件尺寸、窗口 I/O 和 H1 摘要。实验没有训练或参数拟合。五个整数种子控制独立地形，每张底图的三种脉冲密度采用嵌套位置，共 15 个观察。脉冲用均匀随机 16 位值替换选中的原像元。各编码的尺寸包含头、目录和校验。全幅 zlib 的实现每次完整解压，是单独的顺序读取对照。[程序](experiment.py) · [测量摘要](evidence/run/summary.json) · [720 次窗口记录](evidence/run/reads.csv)

| 条件 | 对分块 zlib 的中位节省 | 对同预测器 zlib 的中位节省 | 对禁用补丁的中位节省 |
| --- | ---: | ---: | ---: |
| 0.1% 脉冲 | 46.7% | 11.9% | 61.2% |
| 1% 脉冲 | 38.1% | 6.3% | 54.7% |
| 5% 脉冲 | 18.0% | −2.9% | 38.2% |
| 无脉冲 | 47.6% | 12.3% | 61.8% |
| 均匀 16 位噪声 | 0.6% | 0.6% | 0.0% |

均匀噪声基本触发原样存储。它比全幅 zlib **大 0.7%**，独立目录产生额外开销。Jacksboro 实测地形为 344 行、403 列，TilePatch 占 108,388 字节，逐片 zlib 占 187,204 字节，预测后 zlib 占 135,298 字节。一幅地形不能估计其他实测场的平均收益。[上游 SRTM 来源记录](https://github.com/matplotlib/matplotlib/commit/ed5cd76d231a82)

![不同脉冲概率的压缩位数，以及四种瓦片大小下的归档和窗口读取量](evidence/run/comparison.png)

同一张种子 37、1% 脉冲的图，8/16/32/64 边长的完整归档分别为 12,540/10,373/9,764/9,214 字节。7×6 的内部窗口冷读取分别为 2,307/1,055/1,075/3,567 字节。8×8 需要较大的目录；64×64 需要为小窗口解码更多像元。选尺寸时要同时考虑访问形状与总存储。可用 `python plot_results.py` 根据已发布的两个 CSV 重新绘图，需要 Matplotlib。

## 格式和保证

整数使用小端序。TP01 头是 `<4sIIHB`（魔数、宽、高、瓦片边长、有符号标志）。随后按从左到右、从上到下的顺序为每片写入 `<QI`（相对数据起点的偏移和载荷 CRC32）；头与目录一起再写 4 字节 CRC32，然后顺序写瓦片。最后一片以文件末尾为结束偏移。损坏的目录会在打开时报告，瓦片损坏在读取该片时报告。

原始标记 0 后跟原始 16 位位型。标记 1、2、3 表示左、上、左加上减左上的平面预测。片内首行为左预测，首列为上预测，首像元以 0 预测。模 65536 的有符号残差经 ZigZag 映射后，逐片枚举 0 至 16 位宽 b：

```text
编码字节 = 4 + ceil(像元数量 × b / 8) + 4 × 异常数
```

4 字节头含标记、位宽和 16 位异常数。低位从最低有效位开始打包；每个异常按升序写 16 位索引和 16 位高部。原样存储的成本为 1 + 2 × 像元数。研究使用的 4 表示原始字节 zlib，5 至 7 表示预测残差的 16 位小端字节 zlib。每个瓦片选择单一预测器，边缘片没有填充像元。归档缺少地理坐标、单位、缺测语义及金字塔层级；面向研究的 Python 编解码器会在内存中构造整图归档。在速度或超大文件流式写入方面，本研究未作承诺。

## 研究沿革和参照

- V0 以八个像元手算 10 字节黄金载荷，并在一个实地瓦片上注入从 0% 到 100% 的离群点。高噪声时，原样存储更短，据此保留原样逃逸分支。[探查与复现](evidence/v0/NOTES.md)
- V1 实现 TP01、跨片窗口、CLI、完整流对照、两种消融与真实输入。可逐字节重建示例，逐值复核原数据，重做全部合成测量；研究结果对应 Python 3.12.14、zlib 1.3.2。[验证入口](verify.py)
- PNG 规范详列邻接预测和边界。这里按 16 位像元产生可独立解码的瓦片。PNG 有更成熟的生态和适用色彩模型。[W3C PNG §9](https://www.w3.org/TR/png-3/#9Filters)
- Parquet DELTA_BINARY_PACKED 对列内差值分块选择位宽，规定溢出和尾部填充。这里考察二维空间邻域和异常补丁；Parquet 的列类型与 SIMD 优化不在本研究实现范围内。[Apache Parquet Encodings](https://parquet.apache.org/docs/file-format/data-pages/encodings/)
- zfp 的可逆模式允许逐位还原并处理独立小块。这里以固定 16 位格点、变长瓦片和显式偏移表换取简单的文件 I/O 测量。zfp 支持更多维度、浮点数和压缩模式。[zfp 算法](https://zfp.readthedocs.io/en/release1.0.1/algorithm.html)
- FastPFOR 展示了面向小值整数数组的高性能编解码系统。此处用 Python 实现逐片精确成本选择，未移植其代码，也未比较 SIMD 吞吐率。[FastPFOR](https://github.com/fast-pack/FastPFOR)

编解码及实验代码独立实现。实测 DEM 读取使用者已安装的 Matplotlib 数据；本项目附合成图、汇总、文件哈希和定位方法。原始 DEM 不随包再分发。观测来源、样本及许可核对在 V0 记录内。[来源与许可](evidence/v0/NOTES.md)

### V2 复查 Python 优化模式与两种规则栅格

独立评审发现优化运行会跳过写在 assert 中的磁盘读取。现在每次实验均显式读取并比较结果；在 `python -OB` 下，696 个合成窗口全部读取了元数据之外的瓦片载荷。[复验记录](evidence/v2/optimized.txt)

规则且高度相关的数据也可能更适合 DEFLATE。对于 117×91 的整数平面 1000+x+y、边长 32，TilePatch、逐片 zlib、预测后 zlib 的归档大小分别为 2873、1701、461 字节。对于 67×73 交替取 −32768、32767 的棋盘、边长 24，结果分别为 1482、466、472 字节。重复字串可用很少的压缩符号表示，整数补丁编码仍需逐像元表示低位。两项反例独立于预设 15 组统计。[独立平面试验](docs/reviews/p09.md) · [独立棋盘试验](docs/reviews/p10.md)

### V3 每片择码导出

用 `python tilepatch.py pack source.csv out.tpa --method adaptive` 可以在每块实际试写补丁、普通 DEFLATE 及三种预测后的 DEFLATE 后保存最短载荷。块沿用 TP01 已有标签，原有读取器和窗口定位可直接使用。代价是写入时要试多种压缩，适合只写一次、反复读取的档案。原默认编码器和 15 组首要试验维持预注册的方法。在独立平面、棋盘和半平面半离群混合图上可执行 `python adaptive_study.py --out sizes.csv`，复核完整解码和一个跨四块窗口；混合图可以分块选用不同编码。[逐方法实测](evidence/v3/adaptive.csv)

项目负责人 P02，V2/V3 由主智能体依据三份独立评审补充实现。
