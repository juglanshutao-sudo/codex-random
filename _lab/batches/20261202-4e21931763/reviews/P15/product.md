# P15｜黑白转色谱 · 独立产品验收

评审者 visual_systems_review，未参与实现。[视觉盲审](visual.md)先于说明与代码。以 baf20131 项目子树的独立解包运行。电子读谱、三张 SVG 和三页可裁 PDF 在数字测量范围通过。

## 实际读盘与输出

在 Chromium 156 的 390 px 触屏窗口切换三版圆盘、选定半径、转换顺逆方向和移动相位。用界面设置每版的第 1、4、6 环，两种方向各测八个角位，含半周断点和最后一格。144 次当前读数及对应的 144 次反向读数均与实际 PDF 栅格的墨色一致。第 71 格加一回第 0 格，再减一回第 71 格。刷新含状态的地址恢复到 355°；混入非法环、相位与方向的地址保留有效作品编号，其余字段回到默认。三份独立下载的 SVG 都可打开，宽度为 120 mm。

从网页下载整册后重新打开。三页均为 297.011 × 209.889 mm，外径实测 119.997 mm，校尺 50.006 mm。对每版的六环、两向各 72 格，在 PDF 左半页对实体角位取样；对右半页按行列格心取样，两处的 2,592 对黑白判断全部相同。它同时检验了正反方向、三版各环相位与印刷矩形条的端点。实体裁孔、固定读尺及感知效果均未实测。[独立探针](product/check.py) · [原始输出](product/results.txt)

## 展项与研究参照

- 名古屋市科学馆把转速、角度、光照和观看者列为主观颜色的变化因素。此处可验证的输出是指定半径和相位实际经过的墨与白，纸上留有记录观看条件的空间。[名古屋市科学馆](https://www.ncsm.city.nagoya.jp/cgi-bin/en/exhibition_guide/exhibit.cgi?id=S215&key=B&keyword=Benham%27s+Top)
- Exploratorium 展项是 22 英寸的半黑、半断线转盘，其展评按实际访客观察和访谈。本作以手动一格和固定观察点提供可复查的方向对照，未做该类访客实验。[展项评估 PDF](https://www.exploratorium.edu/sites/default/files/pdfs/PostRefurbReport_benhamsdisk_04.pdf)
- Tanabe 等使用 5 Hz 转盘刺激比较主观色与匹配色的脑反应。项目的静态形状和两向序列均可复现；这组证据只到几何与输出的一致性。[作者论文 PDF](https://www.nips.ac.jp/fmritms/publications/2011Tanabe_CC.pdf)
