# 流量计 S/N 3082 的 18 室实测

George Mattingly（NIST，1993 年 3 月）的高流量校准比对同时记录两台仪器、18 家实验室。原始 ASCII 文件完整保存在本目录，来源为 [NIST Dataplot MATTINGL.DAT](https://www.itl.nist.gov/div898/software/dataplot/data/MATTINGL.DAT)。原件未标明流量单位。

2026-12-03 派生 CSV 保留第一台表 S/N 3082 的 18 个原始十进制读数和所有原室号，不使用第二台仪器。演示尺度 30 为本研究指定，未从原文件估计；阈值 2，对应 60 个原读数单位。四种内部方法均提示 4、6、7 室，6 室的含自身/留一均值分数为 −3.061、−3.241。保留完整结果，精确分数在最后一列。该材料没有随附指定真值，无法由这个案例计算误警率或断定哪室有偏移。

在项目根目录运行：

```sh
python3 demo/mattingly/extract.py | cmp - demo/mattingly/meter3082.csv
python3 consensus.py demo/mattingly/meter3082.csv --scale 30 | cmp - demo/mattingly/scores.csv
```

原数据出自美国国家标准与技术研究院。原始数据及派生数据采用 [NIST 原数据许可说明](https://www.nist.gov/open/copyright-fair-use-and-licensing-statements-srd-data-software-and-technical-series-publications)，附 [分发通知](NIST-NOTICE.txt)。项目 MIT 授权仅覆盖作者创作的源码、图表及合成数据。
