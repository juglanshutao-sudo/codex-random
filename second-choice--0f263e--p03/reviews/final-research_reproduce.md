# P03 独立终验 C

审核人 `/root/research_reproduce`。最终受审提交 `ca5f84664b228a3a2f355355abe0e7e0be8d2bf2`，此前受审 V3 为 `4c0c6467b4ec9f224993cef62df28582e9a6044a`。Python 3.12.14，所有运行均来自冻结子树的干净临时副本。

**结论。** 通过。V1 的服务代价问题及 V3 的极小费率导出缺陷均已关闭。

```sh
project=second-choice--0f263e--p03
scratch=$(mktemp -d)
git -C /workspace/lab-41 archive "4c0c6467:$project" | tar -xC "$scratch"
cd "$scratch"
python -B study.py experiment --out run
python -B audit.py --out audit-run
python -B reprice.py --fees 0,0.1,0.25,0.5,1,2,4 --out prices
python -B study.py fit examples/sales.csv --switch-cost 0.25 > quarter.json
python -B verify.py
python -B verify_extensions.py
python -B verify_reprice.py
python -B reviews/reproduction/probe.py
python -B plot_service.py --dir prices
```

独立重放 1,152 组订货结果，最大成本差 2.13×10⁻¹⁴。V1 平均日节省分别为 0.336883、0.161696，V2 与同一转购率的对照相比节省 0.267717、0.919321。V3 18,928 条定价记录、476 条汇总及两张门槛表和示例 JSON 与发布版本逐字节一致，重绘图一致。三个检验脚本共 15 项通过。

冻结库存时，两种方向的收支平衡费率再现为 0.106851、0.166654。取 0.25，冻结库存分别每日多耗 0.451325、0.080867，重新优化后则分别节省 0.044137 [0.006796, 0.091054]、0.088817 [0.052729, 0.126067]；40 次重复分别有 40 和 23 次改订。示例配置从 (0,8) 调整为 (3,5)。这些结果假定顾客接受替代的概率在所有收费情景中固定。

**V3 缺陷复现记录。** 将 design.json 复制为 small.json，保留首个 regime，设置 replicates=2、train_slots=50、test_days=5，其他不变。运行 `python -B reprice.py --design small.json --fees 0,1e-13 --out tiny-confirm` 返回 1（IndexError）。前三份表已写出，oracle-frontier.csv 为 0 字节。输入验证允许任意正费率，frontier 却以固定的 1e-12 为最小正区间。V3 的这项自定义输入测试失败。

## V4 修复终验

在最终提交的干净副本，保留上述反例的训练时段数 50、重复数 2 和留出日数 5，执行如下命令。

```sh
project=second-choice--0f263e--p03
scratch=$(mktemp -d)
git -C /workspace/lab-41 archive "ca5f84664b228a3a2f355355abe0e7e0be8d2bf2:$project" | tar -xC "$scratch"
cd "$scratch"
python - <<'PYDESIGN'
import json
from pathlib import Path
d = json.loads(Path("design.json").read_text())
d.update(replicates=2, train_slots=50, test_days=5, regimes=d["regimes"][:1])
Path("small.json").write_text(json.dumps(d))
PYDESIGN
python -B reprice.py --design small.json --fees 0,1e-13 --out tiny
python -B reprice.py --design small.json --fees 0,5e-324 --out smallest
python -B reprice.py --out prices
for f in prices/*.csv; do cmp "$f" "evidence/v3/${f#*/}" || exit 1; done
python -B study.py experiment --out run
python -B reviews/reproduction/probe.py
python -B audit.py --out baselines
python -B verify.py
python -B verify_extensions.py
python -B verify_reprice.py
python -B -m unittest -v test_reprice_output
```

两个极小费率调用均返回 0。原反例的重复表、汇总表、收支平衡表和最优区间表依次包含 48、24、1、1 条数据行。最优订货 (0,8) 的区间端点正好是 0 与 1e-13，独立扩展到最小可表示的正双精度数时，导出的上端点正好是 5e-324。默认四份费率表、V1 四份原始表与 V2 三份审计表均与冻结证据逐字节一致。17 项测试通过；独立重放 1,152 份原订货结果时最大绝对成本差仍为 2.13×10⁻¹⁴。

对一次成功运行的四表先取 SHA-256。在输出目录预建发布锁后，以原命令再次运行，返回 2，四个摘要全部保留。另以 Python `unittest.mock.patch.object(Path, "replace", …)` 让第三张暂存表移动时引发 OSError，检查已替换和待替换文件全部恢复为旧版摘要，目录中临时条目数为 0。随后按原命令重试返回 0，四表仍逐字节相同。本次失败测试涵盖可捕获的文件系统异常，未模拟进程被强制终止或磁盘掉电。
