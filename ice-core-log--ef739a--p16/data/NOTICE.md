# FORCE 2020 数据来源与派生步骤

Lithofacies data was provided by the FORCE Machine Learning competition with well logs and seismic 2020.

Peter Bormann, Peder Aursand, Fahad Dilib, Surrender Manral, Peter Dischington (2020), *FORCE 2020 Well well log and lithofacies dataset for machine learning competition*. 发布记录授权为 CC BY 4.0。原始井测资料由挪威政府按 NLOD 2.0 提供。Explocrowd 的地质解释人员参与标注，组织方对测井数据做过清理与部分尖峰处理。本项目独立制作下述子集。组织方、解释者及挪威政府均未背书本项目。[数据及署名](https://doi.org/10.5281/zenodo.4351156) · [竞赛项目](https://github.com/bolgebrygg/Force-2020-Machine-Learning-competition) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [NLOD 2.0](https://data.norge.no/nlod/en/2.0)

压缩包 `LAS_files_Force_2020_all_wells_train_test_blind_hidden_final.zip` 的发布者 MD5 是 `da0d72d5783a780ac71779453d9fbfbf`，实测 SHA-256 是 `042ef1d473100dc12768cae7107a8cead071a394f137af3bc1ddaf8a5d1b8dda`。CSV 选取文件名排序最靠前的十口井，每 20 个原始深度步取一行。移除无标签或五项特征全缺的行，将 LAS NULL 记为空单元格，把井文件名还原为带斜线的标识，用比赛公布的对照表把整数转换为岩性名称。从同一子集中复制三行、去掉标签作推断示例。保留原测量值与单位。[官方字段与岩性码](https://thinkonward.com/app/c/challenges/force-well-logs/overview)

在项目目录用 Python 3.10+ 可从已下载压缩包复建并逐字节核对，日常运行只需仓内 CSV。

```sh
curl -fL -o /tmp/force-4351156.zip https://zenodo.org/api/records/4351156/files/LAS_files_Force_2020_all_wells_train_test_blind_hidden_final.zip/content
D=$(mktemp -d)
python3 data/prepare_force.py /tmp/force-4351156.zip "$D"
cmp "$D/force.csv" data/force.csv
cmp "$D/split.json" data/split.json
```

`force.csv` 的 SHA-256 是 `0d0bde3ba9eac6f5853d0aac233bf362800b255a6d626dcab8789d297ba11a74`。SEG 2016 公开仓库对竞赛数据另列专用条款。本项目采用上列 FORCE 实测数据。[SEG 数据条款](https://github.com/seg/2016-ml-contest/tree/160430c84659785c7cfc74fd380ffa05c387b8cb#licenses)
