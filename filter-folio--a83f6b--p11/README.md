# 滤镜双页 · Filter Folio

一幅图里有涨潮时的栈桥，还有退潮后裸露的沙脊。红滤镜看到栈桥，青滤镜看到沙脊。Filter Folio 把两张灰度原稿编译成一张独立的彩色 PNG，同时给图像作者两份滤镜校样和两张误差图，供作者找出哪些局部可以分别显现，哪些局部需要改稿。

![涨落潮的合成图、红青观察校样及残差](preview.png)

直接查看 [涨落潮合成图](examples/tide-proof/composite.png)、[红滤镜栈桥](examples/tide-proof/red-proof.png)、[青滤镜沙脊](examples/tide-proof/cyan-proof.png)，或看看第二件作品 [窗外／窗内](examples/window-proof/composite.png)。它把雨中的楼群和室内的茶杯叠在同一扇窗上。原图、校样和误差图均为 600 × 360 像素，可以直接下载、放大和比较。

## 五分钟试一张

需要 Python 3.10+、NumPy 和 Pillow。在已经装好依赖的电脑上，编译和查验均可断网进行。首次配置环境可运行 `python -m pip install -r requirements.txt`。以下命令均在本目录执行。

```sh
python folio.py render examples/tide my-tide-proofs
python verify.py examples/tide my-tide-proofs
```

打开 `my-tide-proofs/composite.png` 得到可携带的彩色图。依次打开 `red-proof.png` 和 `cyan-proof.png` 查看模拟滤镜下的亮度。打开两份 `*-error.png`，木板、鸟身或窗棂轮廓上的亮色线条是需要回到原稿检查的位置。误差为「预测亮度减目标亮度」，单位为黑至白归一化线性亮度。炭灰表示零，珊瑚色表示偏亮，水绿色表示偏暗；绝对误差达到 0.15 时颜色封顶。精确值仍保存在 CSV 中。

## 做自己的双页

先将两张原稿从图像编辑器导出为同尺寸、无透明、无 ICC 的 8 位灰度 PNG。目标灰度一律按 sRGB 字节解释。每张图最多 4,194,304 像素。把希望红滤镜读出的图放在前面。

```sh
python folio.py new my-red.png my-cyan.png my-folio --preset leaky
python folio.py render my-folio proof-01
```

`my-folio/` 保存两张独立灰度图和 `folio.json`。复制该目录到另一台装好工具的电脑即可重新打开和编译。工具不会再访问首次导入的路径。编辑该目录的原图或 JSON，再次执行 `render`，指定新的输出目录如 `proof-02`。输出目标的父目录需要已存在。工具遇到已经存在的输出目录会退出，保留先前的校样。

| 工程字段 | 作用 |
| --- | --- |
| `matrix` | 红、青两行，各按 R、G、B 的顺序输入非负有效响应，每行合计 1。同一滤镜在另一通道上的响应会使图像互相串扰。 |
| `rgb_low`、`rgb_high` | 三个通道允许的最低／最高 sRGB 字节，均为 0–255 的整数。相等时锁定该通道。 |
| `profile_source` | 写明系数来自合成假设，或记录测量所用显示器、滤镜、仪器和条件。 |

预置 `ideal` 使用完全分离的红通道和绿蓝平均通道，`leaky` 使用人为给定的两行 `[0.92,0.065,0.015]` 和 `[0.06,0.68,0.26]`。二者都是模拟。要看受限色域的效果，可复制工程，把 `rgb_high` 调为 `[170,255,255]`，编译新版本，比较红色校样的亮部，以及报告中偏差超过 0.02 的像素比例。

`report.json` 记录尺寸、完整参数和各滤镜 MAE、RMSE、最大绝对误差及超过 0.02 的比例。`pairs.csv` 把同一对输入灰度合为一行，保存像素数、输出 RGB 和两份有符号残差。结果过于艳丽时，可同时看原图、分别观察的校样和误差图。滤镜校样中的数字表示每片滤镜自身归一化后的亮度。

## 反求颜色怎样工作

先用 sRGB 传递函数将目标与色域边界解码至线性光强。设滤镜矩阵为 M，每个像素的两个目标为 y，求使两项亮度平方误差之和最小的有界 RGB 向量 x。求解器枚举长方体的内部、面、棱与角。在每组活动约束上求最小二乘解，排除不可行解，再比较目标值。多解时优先接近两目标算术平均所对应的中性灰。两个滤镜一致、响应列全零和锁定通道均有解。代码容许浮点舍入误差。连续最优解量化成 8 位 PNG 后可能有微小误差，所有正式校样及统计来自实际写出的 PNG。

测量自己的配置时，在固定亮度、角度、环境光和滤镜位置下，用小块黑、红、绿、蓝、白测试图读数。对每片滤镜分别扣除该片的黑位，将三个原色净读数除以三者之和。用保留的白、灰阶和混色块复测可加性并另存原始读数。白块净值与三原色净值总和不匹配、负净读数、滤片额外漏光、自动亮度变化都可能使近似失效。软件导出的单通道证明只支持该模型的数字亮度估计。印刷还取决于纸、墨、网点和照明，实物成品要用目标材料做色样。没有进行物理滤镜或印刷实测。

## 实际参照

- Scienceworks 让创作者先画彩色字，用数种玻璃纸查看哪些笔画消失，然后再画一张可揭示的图。这里用两份并列的数码校样与定位误差代替逐张盲试。[Museums Victoria 的工作步骤](https://museumsvictoria.com.au/scienceworks/at-home/play/hidden-messages-in-colour/)
- NGV 的 Carnovsky《Extinctions》用投射光色隐现叠印物种。本项目沿用切换光色来阅读画面的叙事方式，支持作者导入自己的两幅连续灰度图。[NGV 展品记录](https://www.ngv.vic.gov.au/carnovsky-extinctions/)
- Dubois 将立体左右图像通过特定显示器与眼镜的最小二乘颜色投影合成，并给出 Photoshop 伽马校正工作流。这里拟合两个独立灰度目标，在可由作者限制的 RGB 长方体内求解并逐通道导出误差。[Dubois 算法与工作流程](https://www.site.uottawa.ca/~edubois/anaglyph/)
- Woods 与 Harris 将显示原色、滤片透射谱与视觉灵敏度结合，实测不同组合的串扰并讨论黑位与亮度变化。本工具通过两行有效响应近似这些作用，输出标注模拟参数与测量条件。[Woods 与 Harris，方法与验证](https://cmst.curtin.edu.au/wp-content/uploads/sites/4/2016/05/2011-56-woods-harris-using_crosstalk_simulation.pdf)

## 阶段与复核 · 2026-12-01 UTC

| 阶段 | 目标与改动 | 重算及实际证据 | 尚待验证 |
| --- | --- | --- | --- |
| V0 | 独立于图像格式验证有界双滤镜反求。 | `python spike.py`。四组的总平方残差依次为 0、1、0.5、0.08，覆盖可行目标、红通道锁死、同滤镜和交叉泄漏。[原始输出](evidence/v0.json) | 色域压缩下的整图效果。 |
| V1 | 加入可重开的工程、两组原创插图、带参数的 PNG 编译、双校样和逐对残差。 | `python -m unittest -v` 与 `python verify.py examples/window examples/window-proof`。两组各 216,000 像素均经独立标量查验。[运行记录](evidence/v1.json) | 较大尺寸的耗时，以及合成参数与实物印样的偏差。 |

单元测试覆盖四组手算、灰轴、256 个 sRGB 码值、工程移动后复开、已存在目录、零滤镜行、尺寸不匹配和彩色输入。`verify.py` 只使用 Python 与 Pillow，独立读回原稿、合成图、四张校样／误差图、参数和 CSV，逐像素检查通道、残差和有效色域，重新统计全部指标。制版只处理图中实际出现的灰度对，逆解按 4096 对分块。8 位双输入至多出现 65,536 对。

两组原稿均由本项目原创的几何构图与固定种子纹理生成。`python artwork.py new-originals` 可在新目录重画原图。先前同库 Overprint Studio 通过改变三张油墨色版的位置制作套印，Filter Folio 通过给定两幅独立的观察目标反求复合色图。无需下载参考图或在线调用服务。源代码和两幅作品的来源与授权见 [LICENSE](LICENSE)。

### V2 独立复核后的输入修正

独立审查复现了两个可以编译却违反工程声明的输入。V2 统一编译器和独立查验器的文件契约，将引号内的数字及布尔型滤镜值拒绝在具体行列；PNG 读取器检查 IHDR 中的真实位深与颜色类型。构造的 4 × 1、2 位灰阶 PNG 可由 Pillow 自动展开为 0、85、170、255，本工具按 8 位输入约定拒收。错误的校样和输入会返回非零状态及简短诊断。新回归在 V1 上曾失败。修复后六组用例全部通过，两组原有作品均通过逐像素回读。运行 `python -m unittest -v test_folio.InputContractTests` 可重现。

### V3 用测试色块建立自己的响应矩阵

`chart` 会输出八幅中央 160 × 160 色块图和一个空白读数表。保持同一台 SDR 显示器、亮度、镜片位置、测量口径、环境光与仪器积分设置，关闭会改动色温或局部亮度的动态模式。按原尺寸依次显示这些 PNG，让仪器读中央色块。红、青滤镜各读一遍，把同一单位的线性光度仪读数填入 `red_reading` 与 `cyan_reading`。手机自动曝光照片的像素值不能直接做这种读数。

```sh
python folio.py chart my-patches
# 填好 my-patches/readings.csv 后，在 --source 中记录实际使用的设备及条件
python folio.py calibrate examples/tide my-patches/readings.csv my-measured-folio --kind measured --source "显示器、滤镜、仪器、亮度和测量日期"
python folio.py render my-measured-folio measured-proof
python verify.py my-measured-folio measured-proof
```

黑、红、绿、蓝四项参与拟合。对每片滤镜单独计算黑位与三个原色净读数，再除以三个净读数之和，得到一行矩阵。白、50% 灰、暖混色和冷混色保留用于检验。模型对保留色块的预测与黑位校正、归一化的实际读数逐项相减，记录有符号残差。默认最大容许绝对残差为 0.02，可通过 `--tolerance` 设定并留档。某一项超限，命令返回非零，在输出目录保存原始 CSV 与 `calibration.json`，列出失败的色块／滤镜，供排查照明、输入码值和响应非线性。只有通过保留色块检查才生成可编译的新工程。色域限制从输入工程继承。四个保留色块支持有限的模型适用性检查。

没有仪器也能用随附的**合成读数**跑通全流程。两组黑位是 0.53 和 0.8，自设的原色响应分别为 (0.84, 0.115, 0.045) 与 (0.105, 0.635, 0.26)，四个保留色块另加小幅扰动。四块均通过 0.02 门槛，最大绝对残差为 0.006。测试另把白块的红滤镜读数改为 150，工具报告 `white/red` 超限并保存诊断。[示例原始读数](examples/simulated-patches.csv) · [含逐块预测的诊断](evidence/simulated-calibration.json)

```sh
python folio.py calibrate examples/tide examples/simulated-patches.csv demo-calibrated --kind simulated --source "Synthetic readings from a second display/filter model"
python folio.py render demo-calibrated demo-proof
python compare.py
```

`compare.py` 在同一台**模拟显示器**上逐像素评估同一幅涨落潮原稿的三种 8 位 RGB 合成图。三组使用相同的完整色域、目标和观察矩阵，双滤镜合并 RMSE 分别为直接分通道 0.036334、默认串扰预设 0.022533、由合成色块拟合 0.014366。此例的观察器就是生成拟合原色读数的模型，结果说明设备响应匹配在这个设定下的作用。实物准确度和其他设备的改善幅度尚未测定。[逐通道数据与参考矩阵](evidence/simulated-comparison.json)

新版首页校样将栈桥的一段用方框标在合成图上，底部把同一区域的两幅有符号残差放大两倍，额外使用 0.04 的满量程，让桩柱、栏杆和木板误差在正常查看尺寸下可见。原始误差 PNG 继续使用 0.15 的量程。运行 `python proof_sheet.py` 可再生首页校样。

已保存的 [色块拟合工程](examples/calibrated-tide/folio.json) 与 [该工程的合成图](examples/calibrated-tide-proof/composite.png) 可以直接复核。运行 `python verify.py examples/calibrated-tide examples/calibrated-tide-proof` 会用 `folio.json` 中已经保存的响应模型核对输出图像、误差和报告。要查验模型与原始读数的关系，请用上一节的 `folio.py calibrate` 命令从所保留的色块 CSV 重新拟合，并比较生成的校准报告。
