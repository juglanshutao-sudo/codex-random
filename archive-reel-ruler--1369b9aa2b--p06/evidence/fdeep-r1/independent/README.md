# P06 电子表格交接独立复验回执

**通过。** 独立评审者 `/root/p06independent` 从 Git 对象导出了候选提交 `4fed96894b2ede8043747208c0c5e65b25e9942e`，在新的临时目录生成全部工作簿与回传文件。宿主为 LibreOfficeDev 26.8.0.0.alpha0（构建 `2c87e51eeaa2b413ff4ae097b2705eea1995d8e5`），Python 为 3.12.14。本回执覆盖该宿主无界面 Calc 对合成数据的处理。

候选项目树为 `ac79d58deecade46c5db93dedeb310b5d05907e2`。与基线 `2cb25abb990d5c673b575d37a2c48078cc350a00`（项目树 `21301375237c810e1e68b819feda75470a312482`）相比，所有差异都在 P06 目录内。两端的 `ruler.py` 均指向 `fa5a5ec28457ff56fd5acbaf3b4bd73ffa93231e`，另以 `git hash-object` 核对了实际运行的副本。

|真实宿主操作|A2 卷号 / E2 直径|XLSX 与原清单相同的数据格|回传 CSV 与原清单相同的数据格|原校验器对底稿|
|---|---|---:|---:|---|
|20 列作为文本导入，再导出|`000123` / `6.40`，均为字符串|120/120|120/120|退出 0，5 卷 6 情景|
|通用格式导入，再导出|`123` / `6.4`，均为数值|106/120|106/120|退出 2，缺少 `('000123', '24')`|
|让 Calc 再次打开正控工作簿，另存 XLSX 后交回|`000123` / `6.40`，均为字符串|120/120|120/120|退出 0，5 卷 6 情景|

我独立读取了三个 XLSX 内的工作表和共享字符串表，并用 CSV 读取器比较了表头及其后 6 行 × 20 列。两份正控工作簿各有 115 个非空字符串和 5 个空格位。通用格式将 84 个格位写为数值，其中 14 个发生字面变化。三组的 K2 均保留了 `模拟交接 A, 北架「乙」；卡片写作 "6.40"；层厚单位 µm`。[逐组类型、差异坐标、原校验退出码和文件摘要](cells.json)

以通用格式工作簿调用 `receive` 得到退出 2，未产生目标 CSV。另将正控收件的输出路径指定为原清单，命令同样退出 2。原清单的 SHA-256 在两次检查中均为 `47a0f0c1debd2cdef59e6efa63fc24d2a5097d9ee1560181f0c3ee8aa85560ab`。独立执行的单元测试 22/22 通过。[测试输出](unit.txt)

## 从同一提交重跑

在包含下列提交的仓库根目录运行。复验脚本用同一合成底稿产生两组输入；额外的另存步骤使用单独的 Calc 用户配置目录和目标目录。

```sh
revision=4fed96894b2ede8043747208c0c5e65b25e9942e
project=archive-reel-ruler--1369b9aa2b--p06
review_dir=$(mktemp -d)
mkdir "$review_dir/src" "$review_dir/cache" "$review_dir/resaved"
git archive "$revision:$project" | tar -xf - -C "$review_dir/src"
cd "$review_dir/src"
export XDG_CACHE_HOME="$review_dir/cache"
soffice --version
python3 -B evidence/fdeep-r1/replay.py ../run
python3 -B -m unittest -v
cd "$review_dir"
soffice "-env:UserInstallation=file://$PWD/review-profile" --headless \
  --convert-to 'xlsx:Calc MS Excel 2007 XML' --outdir "$PWD/resaved" "$PWD/run/text.xlsx"
python3 -B src/calc_handoff.py receive resaved/text.xlsx run/catalog.csv resaved/returned.csv
python3 -B src/ruler.py --verify resaved/returned.csv --against src/examples/calc-bench.csv
sha256sum run/catalog.csv
python3 -B src/calc_handoff.py receive resaved/text.xlsx run/catalog.csv run/catalog.csv
test "$?" -eq 2
sha256sum run/catalog.csv
```
