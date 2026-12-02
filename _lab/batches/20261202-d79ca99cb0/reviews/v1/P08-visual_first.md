# P08 Aperture Stencil 独立普通评审

独立评审 /root/visual_first。目标是把 DS9 image 闭图形栅格化为 FITS、按像素回查对应源行。冻结 eeb16b96b50ea8a6b18db794d6251d3d1054754d，逐文件取自 Git 对象。Linux x86_64、Python 3.12.14。独立复现 python /tmp/d79-inputreview/independent.py 08，日志 /tmp/d79-inputreview/P08.log。

针对 9×9 图幅，分别写 image;box(5,5,2,8,60) 与只改为 240 度的同一个矩形。用 stencil.py compile 文件 --width 9 --height 9 --output 独立目录生成，再以 probe 目录 7 5 及独立读取 FITS 数据区头后 81 字节作比较。60° 报 17/81、(7,5) 属第 1 行；240° 报 15/81、(7,5) 在外。两个 FITS 恰有 (3,5)、(7,5) 不同。该点相对于中心的横向投影绝对值为 2×|cos60°|=1，纵向为 √3<4，两者都是闭边界内；旋转半圈应保留矩形。

geometry.py 的 rotation 把角度归到 360°，再按浮点 sin/cos 求投影，contains 的半宽仅放宽一次 nextafter。240° 的余弦误差足以漏掉这两点。这个档案能通过读回完整性核验，天文下游却会得到不同科学掩膜。建议对矩形、椭圆利用半周对称并验证闭边界的数值误差；复验上述两档掩膜字节一致、两个端点均选中、外一格仍排除，并试负角或等价角。CFITSIO 作者套件覆盖 1008 个候选像素，但既有对照以非退化样本为主，本例补充了精确边界。独立检查不受支持的 physical 帧返回 2、带行号、不发布目录，修改已保存 source.reg 后 probe 返回 2 并给出完整性诊断。原套件 13/13。
