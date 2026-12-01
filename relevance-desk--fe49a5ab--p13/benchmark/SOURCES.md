# 数据来源、变换与权利

Barbara Kitchenham 提供原始三级研究的筛选数据。Zhe Yu 整理，Zhe Yu、Nicholas Kraft 和 Tim Menzies 发布 FASTREAD v1.3。研究选择结论为人工决定，基准中的 0/1 是发布方对最终纳入状态的编码。原数据发布者列出 CC BY 4.0。ASReview 的 SYNERGY 旧版将字段标准化。随项目交付的 CSV 是标题和二元标签的派生物，以同一 CC BY 4.0 提供。已删除摘要、年份和原始行号，排除了六个有明确重复标记的记录，以规范化标题的 SHA-256 为键，并按键排序。保留异议或纠错时请同时注明原始来源及这些变换。[FASTREAD 数据及许可证](https://zenodo.org/records/1162952) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [ASReview 数据快照](https://raw.githubusercontent.com/asreview/systematic-review-datasets/metadata-v1-final/datasets/Hall_Wahono_Radjenovic_Kitchenham/output/Kitchenham_2010.csv) · [Kitchenham 等原研究](https://doi.org/10.1016/j.infsof.2010.03.006)

项目内 CSV 和评测运行均可离线使用。要核验派生过程，可将上游 ASReview 快照下载到本地后运行如下命令。脚本校验上游文件 SHA-256 及重复标题标签的一致性。
 
```sh
python3 -B benchmark/prepare.py /path/to/Kitchenham_2010.csv > /tmp/kitchenham-titles.csv
cmp benchmark/kitchenham-titles.csv /tmp/kitchenham-titles.csv
```
