# P02 立项提案 · TilePatch

**使用者与决策。** 地学数据工程师需要归档 int16/uint16 量化栅格，并经常提取小窗口。可执行研究回答离群样本密度、瓦片尺寸、相关性如何改变总存储和窗口读取的取舍。在写实现和跑实验前冻结下列主假设。

**主假设 H1。** 以 32×32 瓦片存储局部相关、有少量脉冲异常的 16 位栅格。相对相同头部、目录、尺寸的独立瓦片 zlib level 6，TilePatch 在固定种子的逐图配对比较中，完整文件尺寸相对节省的中位数达到 10%。实验保留原始观测与 H1 失败。另测使用相同预测器的 zlib，后者可能胜出。

**机制、输入和输出。** 对每片独立尝试横向、纵向、二维平面预测与原始存储。对 16 位模差用 ZigZag 编为非负整数，按预测器/位宽精确计算低位平面与稀疏补丁的实际序列化长度，选择最短表示。定长偏移目录定位相交瓦片，解码只依赖片内邻居。输入为带高宽的 16 位等距栅格，输出为可读取完整图、半开矩形窗口的二进制归档、查询读取字节及尺寸报告。

**两个工程难点。** 边界与极值跨越时须对预测/反预测使用一致的模运算。第二，压缩率与读取局部性不能靠忽略片头、异常位置、末尾部分片和索引成本取得优势。须计入实际字节并仪器化 seek/read。

**最大不确定。** zlib 可压缩相关残差并熵编码重复项。稀疏补丁在相关性足够强时才可能受益，效果对离群强度和片大小敏感。高熵对照与真实地形留作外部适用性检查。

**验证。** 至少三个种子和三种异常密度，独立保留无异常/高熵对照。实地对照可用 Matplotlib 随附的 Jacksboro elevation，已确认本机有 344×403 个 int16 栅格，范围 236–1076。和 raw、全幅 DEFLATE、分块 DEFLATE、同预测器 DEFLATE、禁用补丁比较。检验完整图、跨片/边界/单像元窗口、极值与大小不整除。输出按图的原始记录、配对比值和每个窗口实际读字节。独立项目，核心只需 Python 3 标准库。真实 DEM 可选使用 Matplotlib/NumPy 定位和载入当地样本，明确来源，标准实验离线可跑。

**参照与区别。**

- PNG 9.2–9.4 对预测与重建的边界规则作了明确规定；PNG 对字节运算，本项目对 uint16 样本和独立瓦片运算。[W3C PNG Recommendation](https://www.w3.org/TR/png-3/#9Filters)
- Apache Parquet 规范描述块内差分、减最小增量、为 miniblock 逐个选 bit width，以及显式回绕；本项目直接检验 2D 预测与异常补丁。[Parquet encodings](https://parquet.apache.org/docs/file-format/data-pages/encodings/#delta-encoding-delta_binary_packed--5)
- zfp 的独立块与可逆模式说明了局部解码与无损保真的组合。此处使用可变长瓦片目录、补丁和 16 位整型预测，未声称实现 zfp。[zfp 1.0.1](https://zfp.readthedocs.io/en/release1.0.1/algorithm.html)
- FastPFOR 将整数打包应用于小数值占多数的整型列，提供研究对照。[FastPFOR](https://github.com/fast-pack/FastPFOR)
- Jacksboro 实地 DEM 的图例展示了原始 elevation 数组的读取方法。[Matplotlib topographic hillshading](https://matplotlib.org/stable/gallery/specialty_plots/topographic_hillshading.html)

## 独立备选 · RangeCover

数据平台工程师针对只读分块整数列，给闭区间 count(*) 设定最大读取块数。建立确定性等频分箱摘要，对相交箱计算安全上下界，按不确定性最大的块顺序读取，逐步收紧区间至精确答案。输出每次 I/O 后的可证明计数区间与何时达到精确值。难点是重复值使边界处理易错，以及预算相同但元数据成本可能不同。最大不确定是小索引能否覆盖随机列上宽间隔的查询。对比全扫、min/max、等宽桶以及顺序精化，固定 1% 元数据预算，检验每步区间包含真值和读取半预算后宽度。先验目标是在聚簇/非聚簇混合列上，较 min/max 的中位区间宽度缩小一半。标准库可完全复现。工程价值在于为近似计数提供可审计停止规则。参考 [PostgreSQL BRIN](https://www.postgresql.org/docs/current/brin.html) 与 [Apache Parquet page index](https://parquet.apache.org/docs/file-format/pageindex/)。
