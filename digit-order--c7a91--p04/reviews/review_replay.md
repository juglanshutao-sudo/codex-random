# P04 独立复现与反例审查

审查任务为 `/root/review_replay`，项目号 `20261202-c7a91-P04`，受审提交 `3eae1b1edbdb47b8f86237b69e46b7c8ce402545`。用 `git ls-tree -r` 取得项目文件的 Git 对象哈希，逐文件用 `git hash-object` 验证后复制到独立临时目录。以下命令以该项目目录为工作目录。复现使用 Python 3.12.14、NumPy 2.3.5 和 Matplotlib 3.10.8，使用 SciPy 的项目运行在 1.17.0。

## 实验与判定

```sh
python -m unittest -q
python study.py run --out rep-main
python study.py report --raw evidence/main/trials.csv --out rep-report
```

6 项单元测试通过。`rep-main` 的 2,048 行原始误差复现 `evidence/main/trials.csv`，SHA-256 为 `cbda6879e839638004867036d7d9c85e8abc7d7d2de8b493cb9461421145113f`。从原始表再次分析也得到相同图像、文本、24 行统计表和主判据 JSON。按 `docs/preregistration.json`，相对倒序及相对 IID 两个区间的上界分别为 0.198753、0.052625，低于 0.75、0.25。两个冻结判据均得到支持。

独立压力测试用 `quadrature.designs(991,i,10)`、i=0…63，每组由 `np.prod(1+(2*x-1)*WEIGHTS,axis=1).mean()-1` 自行计算早序、反转点阵列坐标的倒序和独立 IID 误差。三者 RMSE 依次为 0.00114982、0.00703521、0.02697874。所得误差比 0.16344 和 0.04262 在该新种子上方向一致；这是同一方向数和同一函数上的描述性复核。

## 可复现问题：报告解析器忽略无表头的多余字段

```sh
python - <<'PYCODE'
from pathlib import Path
rows = Path('evidence/main/trials.csv').read_text().splitlines()
rows[1] += ',orphan'
Path('extra-column.csv').write_text('\n'.join(rows)+'\n')
PYCODE
python study.py report --raw extra-column.csv --out rep-extra
```

冻结 `study.py:load_errors` 仍成功输出 `Report: rep-extra/report.md`。首行数据实际有八列，登记格式有七列。DictReader 将额外字段放在 None 键下，验证仅读取已知键。影响是外部再分析可在输入被意外拼接一列时成功，现有登记表均为合法输入。建议检验每行字段个数并报错给出行号。修复后应对上述案例返回非零退出码，加入尾部空字段与缺字段对照，合法原始表仍能逐值复现两项区间。本次使用同一 SciPy 方向数与 30 位 LMS+shift，其他方向数表的表现仍待验证。
