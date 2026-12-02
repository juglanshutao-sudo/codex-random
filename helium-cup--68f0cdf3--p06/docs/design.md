# 需求、承诺与参照

一位复核材料密度记录的实验员需要知道杯具实际自由容积、两次读数之间的基线，以及独立检验球的偏差。在 IODP 第 330 航次，技术人员用已知体积钢球校准多个测量腔，穿插检查球以识别误差或漂移，并将体积与质量写入记录。EduPyc 教材要求从三压力表格分别计算空杯、标样及样品，区分加压方向。上述工作流已有公开证据。从中推断，能把一批压力读数直接生成可复核计算账本，可减少复核者手工切换方程与转录中间量的工作。没有开展用户访谈。[IODP 航次方法](https://publications.iodp.org/proceedings/330/102/102_8.htm) · [EduPyc 101 教材，第 3–7 页](https://www.thermopycnometer.com/uploads/6/2/9/0/62903005/edu-pyc_101_educational_gas__helium__pycnometer_theory_and_practice.pdf)

以下资料于 2026-12-01 查阅。查看方式均为直接阅读原机构文档。没有实物或软件仪器联调。

| 参照 | 对应能力与本项目实证 | 仍有差距 |
| --- | --- | --- |
| [EduPyc 101](https://www.thermopycnometer.com/uploads/6/2/9/0/62903005/edu-pyc_101_educational_gas__helium__pycnometer_theory_and_practice.pdf) | 两种气流方向的方程和已知体积校准；两种方向均对照前向气体守恒试验 | 软件接收已平衡的读数，无法判断实物是否达到热平衡 |
| [Micromeritics AccuPyc](https://micromeritics.com/resources/understanding-the-uncertainty-and-precision-specifications-for-accupyc/) | 对多次实验的体积和密度计算均值、标准差；解析夹具独立核对 n−1 散布及两种密度汇总 | 不提供厂商的仪器不确定度规格 |
| [Anton Paar Ultrapyc](https://www.anton-paar.com/us-en/products/details/ultrapyc/) | 厂商列有双向气流、多个参考容积等型号差异；程序要求显式选择方向，并绑定一次校准 | 仪器自动选腔、温控、校准记录采集均超出离线复算范围 |

独立手算使用 US4699002A 的公开 A/D 读数。用已知标样定两个腔，使用未参与拟合的第二组球和岩屑验证。专利数据的压力为相对同一低压基线的数字信号，因此文件中 base=0，比例换算因子会约去。公开样品和内部合成夹具分开存放。[原始校准、检验球与岩屑实测例](https://patents.google.com/patent/US4699002A/en)

立项承诺为可离线处理一个普通双腔压力数据文件，保留全量循环与派生量，解释拒收原因。难点一是保证两个填充方向和表压/绝压输入均使用正确的自由体积比，难点二是区分不可辨识的校准、重复性和独立检验。最大不确定性为是否有外部已知压力、质量与密度可同时复核。V0 以公开样品的舍入精度验证这一点。V1 验收要求实测样品与检验球均能复现至文献三位小数，重复测量夹具与解析标准差吻合，可重开报告，失效循环报错且不发布半成品。
