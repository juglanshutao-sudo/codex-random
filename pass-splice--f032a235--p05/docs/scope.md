# 开发约定

地学资料员把同一井、同一测深基准的多趟数值 LAS 汇成递增深度表，逐通道指定趟次优先顺序，在空值和缺测处寻找下一趟。验收包括公开主测与复测件、手算的逆向英尺与正向米、重复曲线、各文件独立空值、近而不等的深度、显式网格歧义、源文件重排。核心难点是保留物理行号和原始数串，以及以精确单位比例判断两个测点是否相同。

- Well Log Viewer 的拼接操作在重叠段按优先顺序挑数，重复名称只使用第一条，需要先清理。此处逐曲线声明优先级、重名序号和候选证据。它的图形交互与视觉选段较成熟。[厂商工作流](https://welllogviewer.starseis.com/log-processing/dataset-operations)
- lasio 保留曲线和井头元数据，宽容处理多种文件。此处将输入收在空格分隔的数值 LAS 2.0，保留物理记录，比通用解析器覆盖的方言少。[lasio 头段教程](https://lasio.readthedocs.io/en/stable/header-section.html)
- welly 的 Curve.to_basis 支持多种插值策略及范围外填充。此处输出测点并集，可按明示网格吸附，输出逐值裁决。曲线分析和插值请在下游处理。[welly API](https://code.agilescientific.com/welly/welly.html#welly.curve.Curve.to_basis)
- CWLS 规范规定 WRAP 模式的深度单独占一行，STRT、STOP、STEP 和深度通道使用一致的单位。文件兼容性参考该规范；工具不签发 LAS 合规证书。[CWLS 2017 修订](https://www.cwls.org/wp-content/uploads/2017/02/Las2_Update_Jan2017.pdf)

能力边界是数字文本、明确的曲线对应关系和已知井／基准。输入可记录同名传感器，但名称相同不能证明测量等价。由资料员审阅清单并核对测量含义、基准与单位。负责人为本批 P05；交付源码、命令行、公开数据节选、实际 CSV 报告及误用回归。
