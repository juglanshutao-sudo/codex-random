# P02 方法与实现独立评审 · V1

批次 `create_batch 20261202-9b6d7c`，评审任务 `/root/review_method`，非 Dot。基线提交 `49be32bb65f9b5f764b38ff91ee45418713b3765`，项目树 `d1a42ee2bbf17f88db667223d0c226528bd87453`。平台 Linux x86_64 6.18.64，Python 3.12.14。使用 `git ls-tree -r 49be32bb -- shutter-walk--9b6d7c--p02` 的清单，逐个以 `git hash-object` 校验后复制到空的临时目录。以下从该目录执行。

## 冻结计划与公平性

执行 `python -B -m unittest -q`（6 项通过）、`python -B shutter_walk.py study --plan examples/study.csv --out separate` 与 `diff -rq separate evidence/v1/study`。12 条件、11272 条轨迹的全部五个文件逐字节一致，原始压缩表可解开。两个方法在每条轨迹上使用相同观测，均使用已知零漂移，无负估计截断。种子在固定计划内各为正且不重叠。成对差取每轨平方误差之差，然后在轨迹之间求均值与标准误。9 帧和 65 帧满曝光、零噪声的差分别为 −0.4068 和 +0.04474。静止带噪和全零组也独立重建成功。

## 自定义计划的重复种子

执行 `python -B shutter_walk.py run --seed -2 --replicates 5 --out signed`，再 `gzip -cd signed/tracks.csv.gz`。默认相机的 5 个种子为 −2、−1、0、1、2。第 0 与 4 行的两个估计逐位同为 (0.999070127033437, 1.1917624761157635)，第 1 与 3 行同为 (0.7744377728098055, 0.6297064084498191)。Python 整数种子在 ±s 上产生相同流，只有三个不同样本。程序仍用五个独立重复的标准误，输出区间 [−0.1541, +0.2212]。建议使用对正负种子均一一映射的播种约定，或在输入时明确排除会使独立样本重复的范围，并验证逐行种子重放。既有正种子计划不受影响。

## 三帧解析风险差丢失符号

```sh
python -B shutter_walk.py run --diffusion 1e-15 --interval 1 --exposure 1 --sigma 1e8 --frames 3 --replicates 2 --out dominant
```

重开 dominant/summary.csv，one_rmse_exact 与 cve_rmse_exact 均为 1.5e16，mse_gap_exact 为 0。将三帧的高斯四阶矩先代数化简，得到差 −4D[D+(σ²−Dτ/3)/Δt]。此处以十进制高精度算得约 −40，同样在 σ=1e4、1e12 处得到 −4e−7 和 −4e9，而软件均报 0。两项 MSE 各约 2.25e32（σ=1e8），在双精度上直接相减失去差值。这一问题影响允许输入范围内解析优劣的判断。建议为差值直接计算稳定表达式，另测三帧强噪声以及 D=0 的极限。上述解析检验独立于两次模拟产生的实测差。
