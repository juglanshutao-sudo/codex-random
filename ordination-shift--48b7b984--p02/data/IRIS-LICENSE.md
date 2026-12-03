# Iris 测量数据

R. A. Fisher (1936), *Iris* [Dataset], UCI Machine Learning Repository，DOI 10.24432/C56C76。[资料与授权](https://archive.ics.uci.edu/dataset/53/iris) · [CC BY 4.0 International](https://creativecommons.org/licenses/by/4.0/)。

来源是 UCI 的 [bezdekIris.data](https://archive.ics.uci.edu/ml/machine-learning-databases/iris/bezdekIris.data)，2026-12-03 读取。按源文件原序保存 150 个观测、原有数值与物种字符串，在 [iris-measurements.csv](iris-measurements.csv) 增加列名，规范为 LF 换行。当年数据的不同发布版本中第 35、38 行有所不同；本版分别为 (4.9,3.1,1.5,0.2) 和 (4.9,3.6,1.4,0.1)。发布 CSV 的 SHA-256 为 7866a81bd4601f74577a9cd0a7f03b35dcb0c361cf1e578a3930697524b0edeb。

四个变量依次为萼片长、萼片宽、花瓣长、花瓣宽，单位厘米。原文件未给植物个体编号，I001–I150 表示本文件一基行序。原测量及其衍生距离表、近邻表依 CC BY 4.0 提供。相关表由 field_study.py 计算，无额外观测或插补；物种未被用于距离计算。
