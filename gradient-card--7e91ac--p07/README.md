# Gradient Card · 扩散梯度采集核对卡

维护者接收一组扩散 MRI 采集文件时，可以给出 bval、bvec 和采集卷数，立即定位缺列、无效数值和异常向量，也可按壳层取回原始卷号。工具在本地读取两张梯度表，只从可选的 NIfTI 文件头取维度。适用于研究数据整理，不能据此判断梯度方向的解剖正确性或做临床诊断。

## 用公开采集运行

需要 Python 3.10 或更新版本，实测 CPython 3.12.14，只用标准库。从项目根目录运行：

```bash
python3 -B gradient_card.py samples/openneuro/run.bval samples/openneuro/run.bvec --volumes 31
python3 -B gradient_card.py samples/faults/run.bval samples/faults/run.bvec --volumes 8 --json
python3 -B -m unittest discover -s tests -v
```

第一条输出 PASS。第 1 卷属于 low-b，第 2–31 卷属于 b=1000 s/mm² 的壳层。31 来自图像头 dim[4]。第二条故意输入有缺陷的八卷表，退出码为 1。其中第 2 卷的 low-b 向量长度为 0.5，第 5 卷的加权向量长度为 0.5，第 7 卷 b 值为负，第 8 卷的 x 分量写成 nan。JSON 的 volumes 列出每列的原始数值分量及范数，issues 给出异常类型和位置，shells 给出可分类 b 值的卷号。[公开采集卡](evidence/openneuro.txt) · [故障报告](evidence/faults.json)

使用自有的单文件 NIfTI 可把 `--volumes 31` 换为 `--image acquisition.nii.gz`。支持 NIfTI-1/2、小端及大端、gzip 或无压缩、三维单卷或四维序列。只使用独立采集计数；把 bval 的列数当作采集卷数会掩盖整套表共同丢失末列。加 `--json` 可保存机器可读报告。退出码 0 表示本次检查通过，1 表示报告中有待核对项目，2 表示参数、文件读取或图像头出错。

## 规则与边界

| 项目 | 核对方式 |
| --- | --- |
| 形状 | bval 一行；bvec 三行分别为 x、y、z。每一行都须等于采集卷数。忽略空白行、允许空格和制表符，卷号从 1 开始。形状不符时报告各行实际宽度，暂停逐卷归属。仅靠剩余列无法定位中间漏写的项。 |
| 单卷 | b 值要求有限且非负，向量分量要求有限。b ≤ 50 s/mm² 归入低 b，允许近零或近单位向量。较高 b 要求单位向量。使用欧氏范数，绝对容差默认 0.01，含阈值端点。 |
| 分壳 | 除低 b 外，把有限非负 b 从小到大排序。以当前组最小值为锚，组内最大跨度默认 100 s/mm²；超出即另起一组。该规则防止相邻差很小的链跨越远距离。壳内卷号按采集顺序。分壳只读 b 值，异常向量所属壳仍可在 issues 交叉核对。 |
| 可调参数 | `--low-b 10 --norm-tol 0.02 --shell-span 60`。b 值和跨度单位为 s/mm²，范数容差无量纲。实际协议决定有意采用的低 b 和壳间距。 |

正确的形状和长度也可能出现在轴反射、行交换、错配同长度文件或同步卷重排后。输入的文件配对与图像方向仍须结合采集元数据和原始记录核验。对于三卷的 3×3 正交表，单看形状和范数通常也判别不了转置。

## 对照已知采集方案

有的采集交付只包含一组完整且自洽的梯度表，但原方案要求两个加权壳。仅检查实测 b 值的分布会漏掉整壳缺失。若交接单另行给出标称壳，可在原命令上追加 `--targets 1000 2000 --target-tol 50`。每个有效加权 b 值若落入唯一目标的容差区间（含两端），程序记录其原始卷号；若同时命中多个或没有命中，分别列出所有候选或空候选。某个目标没有唯一匹配时单独列出。low-b 与不可分类的 b 值不参加标称匹配。原有实测跨度分壳始终保留，可与标称分配核对。

下面要求两个标称壳，演示交接单与现有表不符时的行为。2000 是特意加入的反事实目标，公开采集实际只有一个加权壳。

```bash
python3 -B gradient_card.py samples/openneuro/run.bval samples/openneuro/run.bvec --volumes 31 --targets 1000 2000 --target-tol 50
```

可看到 30 个卷唯一落入 1000，2000 没有唯一匹配，退出 1。JSON 的 sources 记录原始边车 SHA-256、传入的路径和卷数来源；使用图像时同时记录文件头哈希和维度。图像头指纹只覆盖标准头，可用来追溯核对依据。[交接单反例输出](evidence/protocol-mismatch.txt)

## 使用场景与参照

- 2022-05-03，有维护者在单卷采集收到 VOLUME_COUNT_MISMATCH，手动对照 dim4、一个 b 值和三行各一个分量。这个案例说明用户需要看到单卷的实际形状，数据集继承和命名仍可能另有问题。[Neurostars 原帖](https://neurostars.org/t/bids-validator-volume-count-mismatch-error-for-dwi-run-with-1-direction/22508)
- 2024-07-11，一位提交者贴出扩散采集卷数告警。回复建议用 fslinfo 检查图像卷数，并与两份边车表核对。这里将这一步做成能独立保存的卡片，判定针对明确传入的文件。[Neurostars 原帖](https://neurostars.org/t/bids-naming-not-included-and-volume-count-mismatch/29929)
- BIDS MRI 规范 1.11.2 将每一列定义为对应图像卷的三分量向量，并允许低 b 使用零向量。采用此格式及可追溯的列次序；本工具不执行 BIDS 全目录继承检查。[MRI 规范](https://bids-specification.readthedocs.io/en/v1.11.2/modality-specific-files/magnetic-resonance-imaging-data.html#diffusion-imaging-data)
- DIPY 1.12.0 的 GradientTable 暴露 b0_threshold=50 与 atol=0.01。本工具沿用这两个可调默认值，将无效分量逐卷列入报告；不会生成可供模型拟合的 GradientTable。[DIPY 核心接口](https://docs.dipy.org/1.12.0/reference/dipy.core.html#dipy.core.gradients.gradient_table_from_bvals_bvecs)
- MRtrix3 的 mrinfo 能显示壳层 b 值、大小与卷下标。这里采用保留卷号与大小的报告方式，使用可解释的最大跨度法，并显式标注从 1 编号。壳层边缘可能与 MRtrix3 聚类结果不同。[MRtrix3 梯度处理](https://userdocs.mrtrix.org/en/latest/concepts/dw_scheme.html#b-value-shells)

## 样本来源、许可与复核

两份公开梯度表来自 Magnotta、Matsui、Liu 等人的 DWI Traveling Human Phantom Study，OpenNeuro ds000206 v1.0.0，研究方以 CC0 发布。从 CCF 站点 GD31 的第一次采集逐字节复制，文件在本目录缩短为 run.bval 和 run.bvec。原采集完整名称在下面的核验脚本中。独立读取对应公开图像的 gzip 前 1024 字节，解出的 NIfTI-1 头给出 128 × 128 × 70 × 31。不包含图像体素。脚本与故障样本为本项目编写，未复制上述三项工具的实现。[数据集与许可](https://github.com/OpenNeuroDatasets/ds000206/blob/58e3c84e87a129bc7fba61cbd702e76fdb8bb83e/dataset_description.json) · [原研究](https://doi.org/10.1089/brain.2012.0112) · [OpenNeuro 快照](https://doi.org/10.18112/openneuro.ds000206.v1.0.0)

联网时可运行 `python3 samples/openneuro/verify_source.py` 按固定修订核对两张表，并复核图像头哈希和卷数。本地验收和示例均可离线完成。[来源核验脚本](samples/openneuro/verify_source.py) · [本次核验结果](evidence/source.txt)

## 验收与迭代

| 阶段 | 目标与实现 | 实测与余项 |
| --- | --- | --- |
| V0 | 联合核对等长的四卷 b 值与三行向量，用手算范数检查模型是否能捕捉长度匹配的坏向量。 | 第 4 卷范数 0.50，四行都长 4。原型命令 `python3 tests/spike.py`。[输出](evidence/v0.txt) |
| V1 | 加入独立图像头计数、逐卷异常、带卷号分壳、CLI，以及受损和公开输入。难点一是宽度冲突时卷号虚假对齐；难点二是壳边缘链式连接。形状门槛和最大跨度规则分别覆盖两种情况。 | 9 项自动化测试通过，覆盖八组合头格式、端点、错行／缺列、非数、范数溢出、命令退出码和输入字节保护。公开文件的 31 卷均通过。初版交由 P15 独立审查。 |
| V2 | 根据 P15 的反例校正损坏的 gzip 压缩块和数字词法。仅接受 ASCII 十进制及 e/E 指数，可用正负号。 | 11 项测试；相同损坏输入现在退出 2，侧车中的 1_000 返回带原卷号的异常。[测试记录](evidence/v2-tests.txt) |
| V3 | 在实测壳外加入采集方案标称壳核查，并给 JSON 输入加上可追溯的来源和字节哈希。 | 14 项测试；公开采集的双壳反例和合成的重叠容差反例均给出具体卷号与异常。完整空间方向及配对身份仍需核验原始采集资料。[独立审查](reviews/p15-full.md) |
