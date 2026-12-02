# P05 · CF ragged 归档独立评审（V1）

评审人 /root/formats，2026-12-02。对象为 2e758317c1f91c90c5b6bc3bf11eb14646309af7 中的 P05。按 Git blob 核对并在独立副本运行。结论为正常重排及恢复通过，已分配时间的缺测识别需修正。

- 从项目目录运行 `python -B -m unittest discover -s tests -v`，9 项通过，包含 C 库重开。另运行 `python evidence/probe.py` 及 `python examples/demo.py --output weather`。用 scipy.io.netcdf_file 重开生成的 contiguous.nc，clock 为 [0,5,9,1,3,7]，int16 drybulb 为 [143,-32768,155,220,210,212]，中间空站保留。逆转换逐值验证 10 个变量。
- 对 NCAS cfdm 教程原件（SHA-256 ea9429244e5c58b9e71118b8dd18fdb71b14c964c38c0324f36e07099b199c3f）运行 `python examples/demo.py --source ncas-contiguous.nc --output ncas`。4 站计数 3、7、5、9，24 条记录，两次转换后 7 个变量均等价。[样本来源](https://ncas-cms.github.io/cfdm-docs/1.11.0.0/tutorial.html#sample-datasets)
- 错误对照使用 weather-stream.nc 的独立副本。在追加模式把 owner[0] 设为 3，分别运行 `python ragged.py audit badowner.nc` 和 `python ragged.py repack badowner.nc out.nc --to contiguous`。两次退出 2，指出 owner 超出 [0,3)，目标路径未创建。
- **需修正**。在两份新的 weather-stream.nc 副本上分别用 scipy 修改 clock。第一份仅写入 `clock[1] = -2147483647`，保留缺省 _FillValue。第二份保留原时间，添加 `clock.valid_range = numpy.array([0,8],dtype='i4')`，其中原值 9 在范围外。对两份文件运行前述 audit 和 repack，均退出 0、warnings 为空，且写出归档。第一份独立印证批次主写者的发现，第二份说明显式有效范围亦被遗漏。CF §2.5.1 要求先按原编码判断值是否有效，再应用换算。[CF 1.13 §2.5.1](https://cfconventions.org/Data/cf-conventions/cf-conventions-1.13/cf-conventions.html#missing-data-valid-and-actual-range-of-data)
- 位置在 ragged.py 的 check_measurements（第 123 行起）。建议对已分配时间统一处理数值类型、适用的默认/显式填充值及 valid_range、valid_min、valid_max，在 audit 和 publish 前返回指名坐标的错误。保留科学观测中既有的缺测编码，并以封闭区间端点为有效的样本复验。
