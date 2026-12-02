# P01–P04 独立评审 · 科研问题、参照与结论

评审人为任务路径 `/root/review_sources`。职责为问题与已有工作、假设、可反驳性和结论范围。我没有参与这四项的选题、协议制定、实现、实验或修复。本报告记录我从发布数据作的独立运算。方法实现和复现岗位另有评审人。

2026-12-01 UTC 在 Linux 6.18.64 x86_64、CPython 3.12.14 上工作。运行环境设置 `PYTHONDONTWRITEBYTECODE=1`。输入是指定 Git 提交导出的项目，不在快照中写入。下文命令以相应项目目录为当前目录，重跑目标在新建的临时目录。协议散列绑定精确文字，单个含结果的 Git 提交本身只能证明归档版本，不能单独证明首次实验的时间。

## P01 收敛折镜

**V1 通过，H1–H3 在声明范围内获得支持。** 快照 `family-v1/delta-fold--ece7--p01`，提交 `2d0cb84ff96e2a6aebba3177dd3d50ad5bdcf814`。读了 PROTOCOL.md、RESEARCH.md、DEVELOPMENT.md、delta.py、study.py、cli.py，并逐行读取 cases.csv。协议 SHA-256 以 `13fd98925a403c88` 开头，审查输入含 10 个序列、6 个起始下标及 7 个扰动。主要外推与末项使用同一组三个观测值。

- DLMF 式 3.9.7、3.9.8 分别定义三点变换和渐近假设，表 3.9.1 首格为 0.8。本项目的首窗大误差与长期渐近结果可以同时成立。SciPy 的 del2 把外推嵌入 Steffensen 迭代；继续迭代需要额外的函数求值。mpmath 文档支持区分输入表示、相消与误差传播，未提供本项目扰动盒的证明。三份资料的角色有清楚区分，本文的新数字来自规定模型的逐窗枚举。[DLMF](https://dlmf.nist.gov/3.9) · [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.fixed_point.html) · [mpmath](https://mpmath.org/doc/current/technical.html)
- 执行 `python -B cli.py scan`，新 CSV 与 evidence/cases.csv 经 cmp 相同，SHA-256 为 `377c97b5666fb6b135937d19bb75fd545711c2f839f82713201ac62f4c893436`。执行 `python -B cli.py scan --summary` 和 `python -B -m unittest -q`，得到 420 行和 7 项测试通过。我用分数形式 (ac−b²)/(a+c−2b) 独立复算每行有理观测结果，零分母保留未定义。H1 的 12 个单模窗都给 1。H2 的四个倍数依次为 909.65976、59,652,322.99、3.9093746765×10¹²、2.5620477880×10¹⁷。
- H3 的 321 例有证书，另 99 例无法排除零分母。我逐例在三项独立误差盒的八角精确计算外推，共 2,568 次核验均落在给定界内。连续盒的充分性来自二阶差分最多改动 4η 以及分式差的上界推导。η=0 的近极点案例仍有巨大模型误差，构成将证书用于预测误差的直接反例。
- 未见影响主结论的缺陷。证书是输入误差对变换值的约束，概率、最佳外推策略和实际迭代器收益没有相应试验。图表路径为 evidence/pole-scan.png，结论核对使用未取对数的原始分数。

## P02 平移面积台

**V1 的四项单独预测通过，主问题的归因不完整。V3 关闭这一重要问题，通过本职责复验。** V1 快照 `wave1-v1/area-origin--ece7--p02` 按 `887813f1fd7dfe8cfa8a4ef7f725a84e1288f5a7` 审，V3 快照 `p02-v3/area-origin--ece7--p02` 按 `5ddaaf87e951bf3ba32f1a603aec4c3eb0833191` 复验。两版协议与临时预写副本字节一致，SHA-256 为 `00825c50431d480a2fae2ac0129bf5e69b4b45dbdbe5f98d697a60adaae39ecf`。读了协议、实现 area.py、study.py、结果报告和两版 CSV，检查了针形三角形的恒等式及窄条矩形分解。

- Goldberg 的 cancellation 部分解释两个已舍入乘积之差为何失准，Theorem 8 讨论补偿求和。Esri 的生产说明使用基于末点纵坐标和相邻横坐标差的梯形项，另处理曲线段和多个环。本项目首点平移鞋带式可比较其稳定性动机。Python 浮点文档的精确回读、fsum 示范支撑两个诊断选择，该方法没有实测 Esri 的实现。[Goldberg](https://docs.oracle.com/cd/E19957-01/806-3568/ncg_goldberg.html) · [Esri](https://support.esri.com/en-us/knowledge-base/what-algorithm-is-used-by-arcgis-to-determine-a-polygon-000006109) · [Python](https://docs.python.org/3/tutorial/floatingpoint.html)
- V1 执行 `python -B study.py run --out /tmp/ece7-review-sources/area` 并对结果和报告 cmp，两者均一致，5 项测试通过。预先指定的 4 种形状 × 11 个偏移 × 2 个方向 × 4 种算法共 352 行。正方形偏移 2³⁰ 只丢算术面积，偏移 2⁵³ 时先丢掉输入面积。needle 与 strip 分别隔离行列式损失和累加损失。但 V1 每行只报告两者合计，读普通自有环时无法判断两个失准步骤是否抵消。负责人为 P02 项目作者。要求分项核算并保留总账。
- V3 执行 `python -B study.py run --out /tmp/ece7-review-sources/area3`、`python -B study.py rotate examples/ribbon-ring.json` 及 `python -B -m unittest -q`。归档的 352 行、报告及 88 行起点资料分别逐字节复现，7 项测试通过。独立对全部 440 行从分数核对五项之和等于实际输出减理想面积、后四项之和等于算术误差。22 次循环移位保持面积和方向，world_plain 输出误差取 −16、0 平方米。协议不包含轮换试验，README 已标为事后敏感性试验。
- 在我另外生成的凸四边形上运行 `study.py inspect`。输入为 `[[-148453020,-104657550],[146868799,-135957822],[107072942,100313869],[-126005592,129711928]]`。以整数鞋带式独立算出双倍面积 123816969575080329，把四个 binary64 边项转分数精确相加，再和显式左折叠比较。world_plain 的边行列式 −1/2、累加 +4、合计 +7/2 平方米。world_fsum 则为 −1/2、−4、合计 −9/2。两种结果都与新 CSV 分项一致。这也说明换成 fsum 后，最终面积有时更偏离几何真值。V1 问题已关闭，限定为给定运算顺序、有限输入的小型平面多边形实验。主要数据 results/rows.csv 的 V3 SHA-256 为 `51844e50448af2eecbcd7facc42f178881b1e2c53ee2dfe32fcdd4e786492dd6`。

## P03 字节班次

**V1 通过。H1–H3 在所登记输入内获得支持。** 快照 `family-v1/byte-turn--ece7--p03`，提交 `2d0cb84ff96e2a6aebba3177dd3d50ad5bdcf814`。读了 PROTOCOL.md、docs/stages.md、byte_turn.py、study.py、verify.py，以及压缩事件账与试验摘要。六条合成轨迹在 RR 和三个等权 DRR 量子下运行。协议与同项目预写本 SHA-256 同为 `9ac89b6984db33fb9fec5d57759400217694a79f80d49ea2046c57796c23f4a6`。

- Shreedhar/Varghese 论文第 III 节和图 2–4 给出字节额度、活跃队列和赤字结转。tc-drr 手册写明按字节配置量子、活动队列与额度不足时的处理。RFC 8290 对间歇活跃的流另有调度优待。项目保留普通 DRR，并说明省略分类、缓存、处理耗时及拥塞反馈，因此稀疏等待不能套用到 FQ-CoDel 或真实 Linux 端到端延迟。[DRR 论文](https://web.stanford.edu/class/ee384x/EE384X/papers/DRR.pdf) · [tc-drr](https://man7.org/linux/man-pages/man8/tc-drr.8.html) · [RFC 8290](https://datatracker.ietf.org/doc/rfc8290/)
- 执行 `python -B verify.py` 核对 24 本账、26,652 条服务事件的哈希、身份、FIFO、服务时刻和守恒。执行 `python -B byte_turn.py study --out /tmp/ece7-review-sources/byte` 再以 `diff -qr` 比较整个目录，结果相同。重建 trials.json 的 SHA-256 为 `6234d5f67aac660a561d81facfc72169371aa0c176d3a127892906cf258f27f5`。
- 另由原账计算每事件与 [0,36000] 的交集，按 flow 累计。RR 的 ABC/BCA/CAB 最坏份额误差为 16/45、43/120、11/30，Q900 均为 1/60。RR 与 Q3600 四次探针等待分别为 [299,79,159,239] 和 [3599,2479,1359,239]。H2 只预先声明首探针差值 2700 门槛。负对照等长包 Q900 与 RR 的整本账一致，无竞争的各事件都立即服务。
- 另用 30 个 300 字节 bulk 包及一个 80 字节 probe 改变其到达相位，t=3599 时 RR 与 Q3600 同为 1 tick，t=3600 时都为零。说明 H2 的 3300 不能外推作一般等待增量。作者已限定结论，未见阻塞。图表为 evidence/study.png。

## P04 斜向距离

**V1 通过。H1–H3 有原始数据与有限矩形内的证明；H4 的速率只在指定三图的合并分母成立。** 快照 `family-v1/chamfer-compass--ece7--p04`，提交 `2d0cb84ff96e2a6aebba3177dd3d50ad5bdcf814`。读了主协议、归属加项、METHOD.md、study.py、report.py，以及每像素数据和源坐标。主协议及加项与早期临时同名副本一致，SHA-256 分别以 `5d6fd41e2b7bdcc3`、`1c63fa4844a1959c` 开头。

- Borgefors 图 15 的比较沿 x=M 并按 M 归一，和本试验采用的逐点欧氏分母有差别。Hajdu 等的原文题名为 *Approximations of the Euclidean distance by chamfer distances*，列举的三个舍入最坏误差中前两个为 0.0572 与 0.0198，对应本试验的标准 3–4、5–7–11。Felzenszwalb–Huttenlocher 给出精确平方距离的可分离算法；小规模枚举采用等价真值定义，未拿该论文的速度作实测。新结果来自阈值翻转、归属和认证覆盖率。[Borgefors](https://people.cmm.minesparis.psl.eu/users/marcoteg/cv/publi_pdf/MM_refs/1986_Borgefors_distance.pdf) · [Hajdu 等](https://arxiv.org/pdf/1201.0876) · [Felzenszwalb–Huttenlocher](https://cs.brown.edu/people/pfelzens/papers/dt-final.pdf)
- 执行 `python -B compass.py study --out /tmp/ece7-review-sources/chamfer`、`diff -qr` 和 `python -B report.py /tmp/ece7-review-sources/chamfer`。重建目录全部相同，48 组、351,280 像素与掩模组合，pixels.csv.gz 的 SHA-256 为 `7c63a71c7275e5e6d2cc5313536f12ff86ffc522d4fe1413e1def44ac3231494`。5–7–11 的两个线性下界分别由单调的轴向、对角和骑士步达到；这些步保留在端点矩形内。因此边界不破坏公式。位移 (5,1) 有 26 < 5.15²，同时 5.2 > 5.15，构成 H3 要求的翻转。
- 针对 H4，直接从三源坐标计算平方欧氏距离，并用排序绝对坐标差 x≥y，分别计算 3x+y 和 max(5x+y,4x+3y) 得两个掩模每个竞争源的整数代价。重算每点两个胜者集合、相等关系及认证；5–7–11 的精确认证条件为 130d₁²<121d₂²。三种尺寸共有 21,953 个唯一欧氏赢家。5–7–11 的认证数为 1,061、4,125、16,224，严格改判数 2、11、59，新增平局数 5、8、15；3–4 的改判和平局合计 12、55、219。汇总 100/286=34.97%，33² 的 7/12 未达到减半。原文同时披露了合并与单尺寸结果，未见阻塞。轻微书目信息为题名的复数，协议可在勘误中标注，阈值和实测值不受影响。图表为 evidence/directions-and-owners.png。
