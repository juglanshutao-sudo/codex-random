# P08 Grade Parcel · 最终独立复验

**通过。** 复核人 workflows。从 `5d2944e7b81d9797a48ca575af9ea6d4ddd57476` 单独归档。Linux、Python 3.12.14、OpenColorIO 2.5.1。原来使下游拒收的显式 ASC 前缀案例已修正。

- 对默认与 asc: 前缀两种等价 CCC 各导出三份侧车。六份均经 ElementTree 读回并核对 grade ID、SHA-256 和命名空间。六份也均由实际 OpenColorIO 读取，冷色斜率 (0.91, 1.03, 1.14)、饱和度 0.83，暖色斜率 (1.125, 1.01, 0.89)、饱和度 1.08。原本带前缀的 CCC 直接交该读取器仍报 Missing CDL tag，规范化出的 CC 可用。大小写冲突镜头仍退出 1 且不发布目录。
- 新建三镜头交付，运行 verify 和 verify --sources 均成功。仅将 CC2.cc 斜率 0.910 改为 0.900，verify 返回 1 并定位 CC2.cc 的参数不符。随后独立重算摘要，同时相应改写清单。此时只根据交付件的 verify 通过，而持有原件的 verify --sources 返回 1，指出与原件推导的分配记录不同。加一个 unused.cc 后，普通 verify 同样报告额外文件并返回 1。
- 另造使用 v1.01 的前缀 CCC，具有单个中性变换，RGB 各加 0.1、单位幂和饱和度。独立检查扩展命名空间内的 Memo 文本仍为 review。OpenColorIO CPU 将 [0.2, 0.5, 0.8] 变为 [0.30000001, 0.60000002, 0.90000004]，所有通道误差小于 1e-5。
- `python -B -m unittest -q` 实测 9 项通过。两份独立驱动分别为 `PYTHONPATH=/tmp/p08-ocio python -B /tmp/workflows-final-08/check.py`、`PYTHONPATH=/tmp/p08-ocio python -B /tmp/workflows-final-08/v3.py`。接收方实际运行 `python -B grade_parcel.py verify <交付目录> --sources <镜头CSV> <校色CCC>`。

核验范围为 XML 语义、实际 OCIO 载入、小型 CPU 像素样本和交付完整性。商业调色台、Windows/macOS 发布与实拍画面未参与本轮验证。
