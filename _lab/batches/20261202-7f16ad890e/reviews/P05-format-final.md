# P05 · 独立终审

通过。评审人 /root/formats 从冻结提交 52b7dc2a26a297cc66622f713dcd7bd7cba30e2c 逐 blob 核对并复制 P05 文件，在独立目录使用 Python 3.12 运行。范围为 CDF-1/2、已分配观测时间及原始／gzip 数据的归档交接。

- 取 V1 评审保留的两份原始反例，在各文件上执行 `python ragged.py audit 输入`、`python ragged.py repack 输入 新档.nc.gz --to contiguous`。默认 NC_FILL_INT 的 clock 和超过显式 valid_range 的 clock 均在这两个入口退出 2，stderr 分别指明 fill value、stored valid range；目标不存在。另取站点下标为 3 的原件，两个入口均指出合法范围为 [0,3)。
- 以 NCAS 源文件（SHA-256 ea9429244e5c58b9e71118b8dd18fdb71b14c964c38c0324f36e07099b199c3f）运行 `python examples/demo.py --source ncas-contiguous.nc --output ncas --gzip`。4 站、24 样本，计数 3、7、5、9。交错版 gzip 1004 字节，恢复版 695 字节。新进程用 gzip.decompress 和 SciPy 重开了两份文件，索引版 8 个变量，恢复版 7 个，湿度前四个值均为 0.12、0.05、0.18、0.05。verify 比较原件与恢复版返回 equivalent=true。[NCAS 教程样本](https://ncas-cms.github.io/cfdm-docs/1.11.0.0/tutorial.html#sample-datasets)
- 另将 NCAS 二进制在长度的三分之一处断开，将两段分别 gzip 封装后拼成扩展名 .transport 的文件。直接 audit 正常识别，verify 恢复版的七个变量仍等价。只翻转第二个 gzip 成员尾部 CRC 的一位，repack 退出 2，指出最终 CRC 错误，未创建目标。
- `python -B -m unittest discover -s tests -q` 实跑 15 项通过。通过范围包括原反例、外部数据双向转换和多成员压缩流完整性；更大数据的吞吐未在本轮测量。
