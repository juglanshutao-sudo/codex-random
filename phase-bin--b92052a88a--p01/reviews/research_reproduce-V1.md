# P01 V1 独立复现与反例审查

审查人 /root/research_reproduce。冻结提交 56949631ef0c2dc276ecfa8d570ecc3e864dd726，由 snapshot.py 提取此槽已跟踪文件。环境为 x86_64 Linux、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。核对了本槽 selection.json 约定。所有命令在独立副本执行，未修改交付实现。

## 实测结论

默认扫参和每格数据可复现。在默认粒度附近存在两个端点都显示校正占优、内部却有小块原读数占优的区间。建议将这个已披露的局限作为后续改进与验收用例。冻结交付物提供 CSV 与 JSON，此题没有归档图版。

从此槽冻结快照根运行 `python -B verify.py` 得到 54 格 × 5 个积分量、H1/H2/H3、误差恒等式与 594 行重放全部通过。`python phasebin.py sweep examples/study.json --out repro-study` 后 `diff -rq evidence/study repro-study` 无差异；去掉重复相位，427 次校正胜、149 次原读数胜、35 次校正得到负方差。另运行 `python phasebin.py case --shape uniform --step 12 --phase .25 --out coarse`，整段均匀支撑落在 q=3 的一格，独立真值为 Var(Q)=0、校正后 −12，输出吻合。

## 自设挑战与可重放输入

在正方差、无尾部误差的均匀分布内，用两种相位分辨率比较交点。以下命令均从快照根运行，各输出目录须为新路径。

```sh
python - <<'PYTHON'
import json
from pathlib import Path
for n in (32,512):
    Path(f'u{n}.json').write_text(json.dumps(dict(models=[dict(shape='uniform')], steps=[.64], phase_intervals=n)))
PYTHON
python phasebin.py sweep u32.json --out mesh32
python phasebin.py sweep u512.json --out mesh512
cat mesh512/crossings.csv
```

32 段时 32 个独立样点均标为 corrected，0 个交点事件。512 段时出现 8 个原读数胜、504 个校正胜、4 个反转，夹在 [0.201171875,0.203125]、[0.208984375,0.2109375] 及两处镜像区间。独立按支撑与格的交长计算质量，再以 Σq²p−(Σqp)²−1−h²/24 复核，φ=.1875、.203125、.21875 分别为 +.00303270642054、−.0000392935794590、+.00179624366888。此次同号区间确实跨过反向区域。

范围为已知连续总体、无限格、确定性最近格舍入，获胜计数依赖条件抽样。冻结 README 的取样间隔说明准确，作为默认网格识别全部边界的参照尚有差距。建议 V3 若提供细化，则用 h=.64 对应的四次真实反转验收，并在输出本身保留完备性说明。
