# 双桩视距台 · V1 独立评审

评审者为本批独立审查员 literature，负责问题、已有工作、理论前提、证伪条件与图的盲读。审查提交 `fb32ea47c47fa26fa2fa59f6073d513f0215e2e7`。Linux x86_64，Python 3.12.14。从冻结提交按路径用 `git cat-file blob <提交>:<路径>` 取文件到临时目录运行。现场 PNG 和冻结快照的 Git blob 均为 `28bcfd6d7c771181a8a0397551c1ed30bf4178d9`。

**图的初读。** 在打开 README 和实现前，仅看 `evidence/v1-figure.png`。逐站等距时无噪声累计误差为零。全程相抵路线中途起伏，终点仍约 +1.5 mm。同向偏置的原始终点约 +4.5 mm，首站校准却把它移到约 −7.5 mm，端点插值拉回零附近、区间较原始更宽。左右图用共同坐标对比各布设，单位和区间定义可读。单看这张图无法知道全程相抵为何失效。建议在副标题标出六站斜率从 +0.100 变到 −0.025 mm/m，以及第 1、6 站校准。

**方法出处。** 我核对了 NOAA 手册第三章的图 3-3 至 3-5。站内共用角误差时，两边等距足以消去该项；不同方向的视线可能不对称。NGS 备忘录的视准改正使用常数斜率乘累计距差，并记有日间温度变化。这里逐站求和能直接检验常数假设。USGS 水位站手册要求在独立基准点、不同仪高下复查并检查闭合差。作品以合成真值作对照，没有现场独立复测。原 README 的 NOAA PDF 地址在本次检索器未打开，我核对了官网另一存档的对应页。[NOAA 手册](https://geodesy.noaa.gov/library/pdfs/NOAA_Manual_NOS_NGS_0003.pdf#page=69) · [NGS 34](https://geodesy.noaa.gov/PUBS_LIB/TMNOSNGS34.html) · [USGS](https://www.usgs.gov/publications/levels-gaging-stations)

**独立挑战。** `sightline.py` 的两次双桩用相同的桩间总距，故同站方向差 g 的贡献在斜率估计里相消，路线仍保留 g·span/2。用四个内部站同时改变斜率检验端点插值的盲区。复制 `data/route.json`，将六站斜率替换为 `[0,.1,.1,.1,.1,0]`，其余沿用默认。第二个输入再把六站方向差均改为 .02。下列命令在冻结快照执行，单位 mm。

| 实际运行 | 结果 |
| --- | --- |
| `python -B sightline.py --out /tmp/lit41/p01-default` | 原始无噪声终点依次 0、+1.5、+4.5。同向偏置首校 −7.5，插值约 0，插值中央 95% 重复试次区间 [−1.572,+1.519]。 |
| `python -B sightline.py --input /tmp/lit41/p01-hidden.json --noise 0 --trials 1 --out /tmp/lit41/p01-hidden` | 两端校准均为零。同向偏置的原始、首校、插值均为 +8.000，等于四个内部站各 +2。 |
| `python -B sightline.py --input /tmp/lit41/p01-hidden-gap.json --noise 0 --trials 1 --out /tmp/lit41/p01-gap` | 等距三种模式均 +2.400，同向偏置三种均 +10.400。 |
| `python -B -m unittest -q` | 5 项通过。 |

登记预测与受控实验相符。展示应突出插值成立的线性漂移条件。可进一步改变双桩两设站的距差差值，验证固定读数噪声下斜率估计标准差应按距离差的绝对值成反比。本轮未测实物、水准尺沉降、温度序列或现场测量规范的达标情况。
