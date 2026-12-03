# P06 · V1 独立档案与使用复核

评审人为 /root/p07，未参与 P06 实现。2026-12-02 在 Linux、Python 3.12.14，从冻结提交 `f64952f3a67ca40fb7894d812048ef795dea07ba` 的项目树读出源码，在单独临时目录执行。审查对象为 V1 的命令、导出与来源说明。没有接触实物。

## 一项需要返工的来源口径

以 `SOURCES.md` 的链接重新下载 ADS 原始 57 行 CSV，SHA-256 为 `bc4b900ab57067bfb81e243717169a14c68d94151ef36845f8ecca3b07fb9e96`。独立按 Date=Roman、EVEs>0 选出原表行号 2、11、14、17、19、20、23、25、54。逐列核对九条摘录一致，合计 14 片、580 g、92 个百分点。其中七个 Count=1 的逐片读数合计 0.39 EVE。

原档全表的 **Roman 为 49 片、1144 g；Late Prehistoric 为 2 片、9 g；两者合计 51 片、1153 g、0.92 EVE**。发掘报告附录 B 明载两者合计 **48 片、1116 g、0.92 EVE**。EVE 相符，分母的 3 片、37 g 差异尚无文档解释。现有 `evidence/check_claverham.py` 仅在本地摘录内核加总，`SOURCES.md` 的“检查……筛选完整性”超出可独立证明的范围。建议提供读取上游 CSV 的可复现核对入口，列明原档整批、发表整批、正值摘录和单片示例四种范围，保留分歧。导出的 Claverham 摘要显示 7/7、最大器数 7。脱离项目目录阅读时，应能追溯其“正读数且单片”的选样分母。[ADS 原表](https://archaeologydataservice.ac.uk/catalogue/adsdata/arch-6552-1/dissemination/WESTM_2023_22_Pottery_detailed.csv) · [附录 B 第 43 页](https://reports.cotswoldarchaeology.co.uk/wp/content/uploads/2023/12/CR1432_1-Claverham-Works-Excavation-Report.pdf#page=43)

可独立复取原始对照，在项目目录运行：

```sh
curl -fsSL 'https://archaeologydataservice.ac.uk/catalogue/adsdata/arch-6552-1/dissemination/WESTM_2023_22_Pottery_detailed.csv' -o original.csv
python3 - <<'PY'
import csv
from hashlib import sha256
from pathlib import Path
p = Path('original.csv')
print(sha256(p.read_bytes()).hexdigest())
with p.open(encoding='utf-8-sig') as f:
    rows = list(csv.DictReader(f))
for date in ['Roman', 'Late Prehistoric']:
    group = [r for r in rows if r['Date'] == date]
    print(date, len(group), [sum(int(r[k] or 0) for r in group) for k in ['Count','Weight','EVEs']])
PY
```

## 公开入口与独立反例

运行 `python3 -B rim.py examples/claverham field-out --by fabric,form`，得到 `7 sherds | 7/7 rims measured | EVE 0.39 | maximum vessels 7`，重开 report.json、groups.csv 与 cross-context.csv 后数字一致。`python3 -B -m unittest discover -s tests -q` 得到 8 项通过。

另造下列五片数据。在 `--by context` 下，01、02 为单元“01”的 33.3333% 与 66.6667% 口片；03、04 属另一单元“1”，分别为未知与实测零口片；05 是“01”的体片。确认 03–02、02–01 跨单元且跨胎质，04–03 为可能，05–04 为异器。结果为 `5 sherds | 3/4 rims measured | EVE 1.0000 | maximum vessels 3`。按单元得两个局部上限 2、2；“1”的覆盖率 50.00%、EVE 0。跨单元清单成员为 [01,02,03]，fabric_review=1。可见前导零、实测零和未知在导出重开后均保留。

继续尝试写入同一输出目录，返回码 2，逐文件字节核对原报告完整。在接合表加 `01,03,different,contradiction` 后运行新目标，返回码 2，诊断为 `01, 03 are confirmed connected and marked different`，未留下输出目录。复核当时的独立脚本、原档、原始输出分别保存于临时证据目录 `umber-p06-field-v1` 的 independent.py、upstream.csv、raw.txt。冻结树包含 README 与运行入口，尚缺批次要求的 project.json。

分组、跨单元传递、计数和异常恢复在上述记录上成立。修改来源核对与交付说明后可做最终版本复验。
