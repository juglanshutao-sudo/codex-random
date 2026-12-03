# P01 独立复现与反例评审 · 第一轮

评审 C 从冻结提交 `9cc3d20bbbdddd8d12af172b06e40a76eff75e56` 的项目子树单独归档，在临时目录运行命令。本记录只评估该提交。实际运行环境为Linux 6.18.64 x86_64，Python 3.12.14，NumPy 2.3.5，SciPy 1.17.0，Matplotlib 3.10.8，Agg 后端，OPENBLAS_NUM_THREADS=1。依赖已安装。

```sh
project=contact-pulse--b32bae--p01
review_dir=$(mktemp -d)
git archive --prefix="$project/" 9cc3d20bbbdddd8d12af172b06e40a76eff75e56:"$project" | tar -xf - -C "$review_dir"
cd "$review_dir/$project"
export MPLBACKEND=Agg OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="$review_dir/mpl"
```

## 重建、数值与图

```sh
python v0.py > ../v0.json
python experiment.py --config example.json --out results
python verify.py --evidence results -v
python experiment.py --fit evidence/sample_trace.csv --side cross --stage transient --out refit
```

6 项测试全部通过。V0 给出同侧和跨侧平台的灵敏度秩 1、2，标准输出与 evidence/v0.json 字节相同。完整实验产生的 18 个文件与归档逐一逐字节相同，包括 320 次拟合及对应原始观测。

- 250 W/m² 时，跨侧平台有 40/40 个双端点，覆盖 35/40。两种瞬态均有 40/40 个双端点且覆盖 37/40，中位宽度由 0.0009546932 降至 0.0007938570 m²·K/W。同侧平台有 0/40 个双端点。独立执行外部记录入口得到 R=0.0037050817、B=0.0082116784、R 区间 [0.0033104657, 0.0041033387]。
- 8 W/m² 时，两种瞬态仅各有 4/40 个双端点，条件中位宽度同侧 0.01955135、跨侧 0.03002787 m²·K/W。成功子集各仅四次且可能不同，无法推及所有重复。
- 实际打开重建的 1600×1280 联合残差图，左上可见长斜谷，右上只在生成点附近形成局部谷，下排瞬态残差面为闭合轮廓。1920×784 的第二张图左侧表现同侧平台的平底剖面，右侧采样点与升温曲线对应。两图 SHA-256 依次为 `3c4c3baad62d9638a4bd750fa10aac493c2705956aefa428557fe4ad1945b4fc`、`ebff55b0af8cb1ff35621d333eaecb55bfd5a31add64935fdf05f0daf685d286`。

## 独立压力条件：同一读数的重复复制

按协议几何取真实 R=0.004、B=0.008 m²·K/W。给跨侧平台两探头的真实温升分别施加 +0.08、−0.08 K 的固定误差，将所得同一对测值重复 2 次及 16 次。此操作引入完全的时间相关，新增行没有提供独立测量。

```sh
python - <<'PY2'
import csv
for n in [2,16]:
    with open(f'../dup{n}.csv','w') as f:
        w=csv.writer(f)
        w.writerow(['probe1_K','probe2_K'])
        w.writerows([(5.691111111111111,3.0866666666666664)]*n)
PY2
for n in 2 16; do
    python experiment.py --fit "../dup$n.csv" --side cross --stage plateau --out "../dup$n"
done
```

| 复制行数 | R 拟合 | R 下端 | R 上端 | 区间宽度（m²·K/W） |
|---:|---:|---:|---:|---:|
| 2 | 0.004640 | 0.004012812 | 0.005267188 | 0.001254377 |
| 16 | 0.004640 | 0.004418255 | 0.004861745 | 0.000443489 |

两次最小 χ² 都小于 4×10⁻²⁷。复制 8 倍后，宽度约缩小 √8 倍；真值在两次报告区间之外。忽略远离真值的非负约束时，若每探头仅抽一次独立高斯误差并复制 16 次，闭式线性模型的实际覆盖率为 2Φ(1.95996/4)−1≈37.59%。此条件具体呈现 README 声明的独立噪声边界。固定种子、给定读数预算与噪声条件下，未发现主结论复现差异。
