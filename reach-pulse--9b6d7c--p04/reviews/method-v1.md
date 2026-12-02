# P04 方法与实现独立评审 · V1

批次 `create_batch 20261202-9b6d7c`，评审任务 `/root/review_method`，非 Dot。基线提交 `49be32bb65f9b5f764b38ff91ee45418713b3765`，项目树 `86523198b767e8b7f684e82f92334dca7327d852`。平台 Linux x86_64 6.18.64，Python 3.12.14。使用 `git ls-tree -r 49be32bb -- reach-pulse--9b6d7c--p04` 的清单，逐个以 `git hash-object` 校验后复制到空的临时目录。以下从该目录执行。

## 原始扫描与公平性

执行 `python -B -m unittest -q`（8 项通过），`python -B experiment.py separate` 产生 10 场、511 个样本、660 组有理数扫描，三个文件与 evidence 中同名 CSV 逐字节相同。独立读取 sign_sweep.csv，以 Fraction 直接算无量纲的 D=2(1−X)+d、h₀=(d−2X)/D、h₁=4d/D²、h₂=h₁[2(1−X)−d]/D。660 组的三项与观察全部精确相等；230 组在区间内，100 组在下界下方，330 组在上界上方。后续各项按 c 成比，足以解释必要性。

重开 events.csv 核对，全部五场三角洪水的入流体积恰为 1,728,000 m³。折点在所有采样格上，可公平比较连续峰与离散峰。单采样脉冲宽度随时步改变，只用于检验符号。全事件体积余差绝对值的最大值为 1.990e−10 m³，记录同时计入末态蓄量。

## 十进制闭区间端点误分类

```sh
cat > boundary.csv <<'EOF'
time_h,in_m3_s
0,0
1.2,1
2.4,0
EOF
python -B pulse.py boundary.csv --k 3 --x 0.2 --out lower.csv
```

输入的十进制量满足 d=2KX=1.2，应归入闭区间，首项应为零。终端 JSON 却显示 `positive_for_every_event: false`，并同时显示 `first_negative_step: null`；lower.csv 第 1 步为 −3.7007434154171876e−17。原因是二进制运算使 2×3×0.2 稍大于输入的 1.2。上界也受影响，例如 K=3、X=0.3、d=4.2 时得到 c=−1.0573552615477683e−16。数值泄漏本身很小，但布尔结论翻转，涉及本研究直接回答的问题。建议在分类环节保留十进制文本的精确语义，或采用明确说明的舍入政策，并核对端点及其两侧足够接近但确实越界的输入。不能只放大首次负流报告容差，它并不参与此布尔结论。
