# 数据与许可

Pederson N. (2023), *Tree Ring Data from the Harvard Forest EMS Tower 1896-2014*, Harvard Forest Data Archive HF407 v.4, Environmental Data Initiative. 档案明确授予 Creative Commons CC0 1.0。访问日期 2026-12-01。[档案说明与许可](https://harvardforest1.fas.harvard.edu/exist/apps/datasets/showData.html?id=hf407) · [版本 DOI](https://doi.org/10.6073/pasta/556da43b5e8ed5ac8d3eabb09d046eea) · [CC0](https://creativecommons.org/publicdomain/zero/1.0/)

- `TP_BELE.rwl` 来自原 ZIP 成员 `Tuscon RWL/TP_BELE.rwl`（目录拼写与档案一致），18 行完整原字节，SHA-256 为 `6b153f7c609fc37e40fcedcefddd068262654103075e8828d9386deeb5e85973`。原 ZIP 的 SHA-256 为 `eb40fdd6c61c3046eecc2979bd2d8f60b88d5c1ea840ac6168983fbcb82598ef`。[原始 Tucson ZIP](https://harvardforest.fas.harvard.edu/data/p40/hf407/hf407-06-tp-rwl.zip)
- `hf407-03-bele.csv` 来自同档案**单独发布的年度测量表**。保留表头及 `site=TP, species=BELE, type=rwl` 的全部 164 行，保留行序和原行字节。它是同一组测量的另一种发布表示，提供来自档案的期望值。源 CSV SHA-256 为 `d05091752fd299835996f37a73506822573887d67d45f6e81047427169944c37`。[原始年度 CSV](https://harvardforest.fas.harvard.edu/data/p40/hf407/hf407-03-tp-tree-ring.csv)
- `edge-synthetic.rwl` 与 `conflict-synthetic.rwl` 是本项目原创合成记录。前者覆盖两种精度、真实零值、跨行缺年、空槽、负缺测码与细精度的合法 999；后者在粗精度系列中放入冲突值。本项目对它们的修改均为软件演示。
