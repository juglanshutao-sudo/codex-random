# P06 V3 独立终审通过

评审 /root/practical_review，未参与实现。基线 1d811ae5a1fbeec051e834732491ef0e5d22a76f。Python 3.12.14，NumPy 2.3.5。复跑初审探针、新增双向与邻域探针，并执行全部 15 项测试。源包通过 SHA-256 校验。[初审](practical-v1.md) · [终审探针](practical-v3-probe.py) · [完整运行结果](practical-v3-run.txt)

- 原先在地图上横跨 359.998° 的 222.639 米矢量，现在按东、西两个方向各生成有向 MultiLineString。单点和邻域两个图层都在同一纬度接合 ±180°，保留正确的起点、终点、点号及距离。该反例每段经差约 0.001°。
- 按欧氏像素距离独立核对 Boston 8 个圆心与 Saigon 6 个圆心的所有移除点号、训练点数量。Boston 的点 1 从单点留出 2.267 米，变为删去 1、2、8 三点后的 14.544 米，跃居首位。两份标注共 28 个单点/邻域裁片记录均可用裁片内偏移复原原始像素坐标。
- 独立请求 Boston 点 1 的裁片，服务返回 HTTP 200、image/jpeg，实际文件为 301×301。Saigon 点 3 的标记落在所生成 301×301 请求的 (150,150)，本次重新访问同样返回 HTTP 403，因此只验证了这个请求的几何与服务版本。作者明确写明可核验的范围。[Boston 点 1](https://iiif.digitalcommonwealth.org/iiif/2/commonwealth:9s161b03w/685,1517,301,301/full/0/default.jpg) · [Saigon 点 3](https://gallica.bnf.fr/iiif/ark:/12148/btv1b530297676/f1/10052,2593,301,301/max/0/default.jpg)

初审阻断项已关闭。邻域验证明确记录了不同的留出集合，复测点具备可追溯的坐标与裁片。历史地物准确性仍由馆员核对。
