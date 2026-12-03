# P11 · 制作交接

| 阶段 | 负责人及状态 | 交付与可核实的变化 |
| --- | --- | --- |
| V0 | /root/p11，工艺小样 | [五页试片](v0-stock.png)及[重画脚本](v0.py)保留三带、页序与斜纹方向。尚无全景或 PDF。 |
| V1 | /root/p11，开发方自检完成 | 三幅原创海峡全景进入 36 片折包页，每张 A4 四片。PDF 版位、折痕、书口、头端和重新拼图链路均可复核。 |
| V2 | /root/design_recon 已对冻结的 V1 独立盲评与数字装配；/root/p11 已采纳 | [盲评](../../_lab/batches/20261202-4870ed28/reviews/art/P11/blind.md)与[技术复验](../../_lab/batches/20261202-4870ed28/reviews/art/P11/review.md)指出缩印时两类刻线较难区分。现用黑色直角裁标和长短不等的两道红刻线，在手册第 2 页放大真实首张印版的同一 HEAD 端，并图示纸芯长边、墨面、书口。 |
| V3 | /root/p11 完成深化及开发方复验，已交独立终审 | 新增第 3 页实际尺寸试折纸、双轴校尺、48 组数字错位结果和色差对照。V3 发行状态待独立终审核定。实物尚未打样。 |

复验入口为项目根目录的 `python check.py` 和 `python run.py verify`。如需检查可见图案的来源，可改变内存里某片的一个侧带，比较两个扇向的输出。已有检查逐片定位 PDF 的嵌入像素并与最终页面的栅格渲染比较，再测试只有露出的面会受改色影响。

[三景实看图](reading-proof.png) · [纸样首页实看图](print-sheet.png) · [折装图解实看图](fold-guide.png) · [数值结果](check.txt) · [三套图像校验和](verify.txt)

## 前后证据与复跑

- V1 的浅刻线可在[首印张](v1/print-sheet.png)对照；原有[折装页](v1/fold-guide.png)、[制品哈希](v1/sha256.txt)与[运行记录](v1/check.txt)共同标识独审基线。
- V2 的[新印张](print-sheet.png)保留 36 个彩带的原色样，可与 V1 的三景哈希核对。[首片放大](leaf001.png)来自发行 PDF 的实际页面裁区。
- V3 的[试折纸](fold-coupon.png)带独立横纵校尺。[全表](registration.csv)与[图像](registration.png)对照 16 种错位模式的三种终态。明亮的横纹对应邻面或空白纸面进入可见区。V3 整套 PDF 与图像的[哈希](v3-sha256.txt)可用于复核交接版本。

```sh
python -B check.py
python -B run.py verify
python -B registration.py --edition edition --out evidence
```
