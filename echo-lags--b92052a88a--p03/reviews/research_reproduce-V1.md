# P03 V1 独立复现与反例审查

审查人 /root/research_reproduce。冻结提交 fc6fa873b563610df78db56185bc071ca42860d1，由 snapshot.py 提取此槽已跟踪文件。环境为 x86_64 Linux、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。核对了本槽 selection.json 约定。所有命令在独立副本执行，未修改交付实现。

## 实测结论

五组默认研究与 91 对实测水文数据逐文件复现。合法的共同响应单位缩放会让公开 study 入口在计算解析参照时崩溃，需要修正。

打开 study.png 和 observed.png 的首轮观察为：主组中同滤波后两峰更清晰，短且噪声强的条件三法恢复率都很低；实测河流两条标准化曲线相近，零滞后占主导。实跑 `python echo_lags.py inspect --csv examples/delaware.csv --max-lag 8 --out river` 和 `python echo_lags.py study --out repro-study` 后分别与 results/river、results/study 递归比较，两组输出中的 CSV、JSON 和两张 PNG 均字节一致。拟合系数 .8536，实测共同响应时刻 82；主组原始/拟合为 3/240 与 240/240，短噪声组为 38/240 与 17/240。`python -B verify.py` 实际通过 13,185 行复算、全部正式重放、范围及错误输入检查。

## 自设挑战与影响

同时改变两个脉冲振幅与输出噪声标准差的计量单位。Pearson CCF 及排序在正的整体缩放下不变，两组参数均通过项目定义的输入校验。

```sh
python - <<'PYTHON'
from pathlib import Path
import json
for name,s in [('regular',1),('small',1e-200)]:
    obj=dict(name='units', b1=s, b2=.55*s, noise=.5*s, seed=502, n=64, trials=10, calibration=19, audit=10)
    Path(name+'.json').write_text(json.dumps([obj]))
PYTHON
python echo_lags.py study --config regular.json --out regular-test
python echo_lags.py study --config small.json --out small-test
```

常规尺度 raw 恢复率 10%、fitted 60%；缩小尺度的命令退出 1，无结果目录。回溯到 echo_lags.py run_study 调用 model.py population（冻结版本第 117 行）时触发 ZeroDivisionError。响应平方项在求理论方差时下溢。解析曲线可用先除以最大响应系数/噪声的同一正尺度求得，无需把计量单位带入分母平方。验收应以以上两文件分别产出可打开的完整结果、相同 lag/恢复率与数值容差内一致的总体 CCF，再重放 15 组基线。

范围：AR(1) 平稳单输入、等间距与独立白噪声输出。不能由两站曲线或邻近探索峰确认真实传播时延。与 SAS/R 参照相比，公开研究能区分解析和拟合曲线，缩放稳定性仍有实证缺口。
