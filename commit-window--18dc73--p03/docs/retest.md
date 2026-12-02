# 组提交重放最终独立复验

**通过。** 复验人 `/root/verify_research_final`，Linux、Python 3.12.14。按[方法评审](review-method.md)、[来源评审](review-sources.md)和[复现评审](review-repro.md)重打两个文件发布反例、主矩阵与末批实验。

| 版本 | 项目源码提交 | commit_window.py SHA-256 |
|---|---|---|
| V1 | `2cb36b693fb10d8d528b830f4ad7ffe2f4b0cfed` | `5ee61619307667fbf09b90e20cd04823a9ad6488726770f7ccc6ba589894673f` |
| 复验版本 | `cb5182367db6e03a86af6120595df0a558965204` | `19997759c86884b5b5399cdd2a1ab6550a0ff868d722ac2d29a1d86c8555f4b6` |

`experiment.py` 的两版 SHA-256 为 `451492b5838fa14056f19bc5a533e596c94d593b9cddaca18bdbc07a813ec7eb` 和 `153718bc6edc60b38fa2d414da868ef7b15459abb75f8bfe769d8782fb346dce`。当前追加的 `endpoint_study.py` 为 `40260b5d86445f209e030eda8db45cd95e842bd779de545df3eee9e3a23cafa0`。

## 同名和混批

从项目目录运行。碰撞输入及两个旧结果均放在独立临时目录中。

```sh
d=$(mktemp -d)
git show "2cb36b6:$(basename "$PWD")/commit_window.py" > "$d/v1.py"
for version in v1 current; do
  script=commit_window.py
  if [ "$version" = v1 ]; then script="$d/v1.py"; fi
  same="$d/$version-same"
  partial="$d/$version-partial"
  mkdir -p "$same" "$partial/requests.csv"
  cp data/hand.csv "$same/batches.csv"
  python -B "$script" "$same/batches.csv" --close-us 1000 --out "$same"
  cmp "$same/batches.csv" data/hand.csv
  python -B "$script" "$same/batches.csv" --close-us 1000 --out "$same"
  printf 'OLD' > "$partial/batches.csv"
  printf 'OLD SUMMARY' > "$partial/summary.json"
  python -B "$script" data/hand.csv --close-us 1000 --out "$partial"
  head -1 "$partial/batches.csv"
  cat "$partial/summary.json"
done
python -B check_output.py
```

| 输入／目的地 | V1 实得 | 当前实得 |
|---|---|---|
| 输入即 batches.csv | 首次退出 0，输入改变；重试退出 2 | 首次及重试均退出 2，输入字节相同 |
| requests.csv 已是目录，其他两个文件有旧值 | 退出 2，batches.csv 被改为新表头，summary.json 保留旧值 | 退出 2，`OLD` 与 `OLD SUMMARY` 均保留，目录仍在 |
| requests.csv 是源 CSV 的符号或硬链接 | — | 两种均退出 2，源字节均相同 |

对合法新目录及同内容的完整重试，`check_output.py` 实得 `Source preserved, complete retry identical, failed publication leaves old contents intact.`。当前发布以同一父目录的目录更名为基础，非空且内容不同的目录需另选输出地址。

## 主结果、末批与反例

```sh
python -B check.py
python -B commit_window.py data/hand.csv --policy deadline --capacity 4 --window-us 60 --setup-us 100 --per-record-us 10 --close-us 1000 --out "$d/hand"
diff -rq evidence/hand "$d/hand"
python -B endpoint_study.py > "$d/endpoints.csv"
cmp results/endpoints.csv "$d/endpoints.csv"
python -B endpoint_study.py 128 255 256 257 512 1024
```

主核查实得 `72 policies × trace × cost cells, 7934 batches, 18432 confirmations; H1: 17 witnesses, H2: 6 reversals`，九件输入／输出重建后逐字节一致。手算例的三件输出逐字节相同，4 次请求、2 次同步、p99 为 210 µs，排空耗时 300 µs。

从重验的矩阵另读出固定成本 80 µs、逐记录 12 µs 的四格。平滑流的 eager／40 µs 等待窗分别为 p99 258／266、同步 104／103；八项突发流为 p99 301／245、同步 64／32。README 开篇现已标明 80 µs。固定成本 240 µs 的稀疏流，等待使 p99 从 276 增至 316 µs，却同样需要 256 次同步。

追加实验重放 249–264 共 16 种长度、1,152 个格点；输出与归档逐字节相同。另按原评审的六个长度，所得“共同改善数／逆序数”依次为 128→18/6、255→15/9、256→17/6、257→7/6、512→17/5、1024→17/5。增加一项可使改善计数由 17 降至 7。两项存在性判据在所测长度成立。原登记给出判据、负载形状，具体成本与窗口在实验实现中确定。每组均为确定性模拟，尾部位置、设备成本和负载形状直接改变结果；没有实际设备时延标定。
