# Chromium 十进制评分复验

2026-12-03，使用 CitoLab QTI Components 9.6.2 和 Chromium 156.0.8078.79。评审、协调者与作者分别在旧版本运行十进制用例，三份 JSON 的 SHA-256 均为 `4ecc73db8e7638f9cb058896787498c150b17be4ebee0675b7b09c8be27dcc4d`。三次均为 9/16，相同七条的原始分数与精确十进制存在不超过 10⁻¹⁶ 的差异。[独立发现 P08-2](../reviews/final-product.md)

| 修订后实际输入 | 匹配作答 | 退出码 | 观察 |
| --- | ---: | ---: | --- |
| 原始十进制题包 | 16/16 | 0 | C1+C2 的原始值 0.30000000000000004，期望 0.3，误差 4×10⁻¹⁷。[全部响应](player-decimal.json) |
| 把 C1 的映射从 0.1 调为 0.100000001，保持原参考表 | 10/16 | 1 | 六种作答出现超容差错分，部分组合被上下界截断。仅选 C1 即检出 10⁻⁹ 差异。[全部响应](player-score-control.json) |
| 馆藏题库第二题最少选两项，保持原参考表 | 22/27 | 1 | 五种作答仍可算出相同分数，播放器均判为无效。[失败行](player-control.json) |
| 原版馆藏题库、原版 Moodle 四题 | 27/27、26/26 | 0、0 | 两套均重新实际点击，得分、有效性和可见反馈相符。[馆藏题库](player.json) · [Moodle](player-moodle.json) |

比较规则仅用于第三方播放器的数值结果。以十进制解读原始分数和参考值，记录两者差值的绝对值；缺失或非有限结果失败。使用零相对容差、10⁻¹³ 绝对容差。GIFT 最小百分比增量 0.0000001% 相当于 10⁻⁹ 分，允许的浮点尾差只及其万分之一。源文件和包内 XML 的审阅继续精确比较十进制得分与映射。

## 重跑

先按 README 准备 Chromium 与播放器缓存。下列命令在项目目录执行，临时目录可自行选择。

```bash
mkdir -p /tmp/press-decimal
python press.py convert examples/decimal.gift -o /tmp/press-decimal/decimal.zip
python press.py review examples/decimal.gift /tmp/press-decimal/decimal.zip --responses -o /tmp/press-decimal/decimal.csv
python tools/player_check.py /tmp/press-decimal/decimal.zip /tmp/press-decimal/decimal.csv --cache /tmp/press-player -o /tmp/press-decimal/actual.json
```

复制并改动两个包的 XML，随后分别与原参考表比较。下方两个播放器命令都应退出 1。使用系统 Chromium 时在各播放器命令中追加 `--chromium /usr/bin/chromium`。

```bash
python - <<'PY'
from pathlib import Path
from zipfile import ZipFile

work = Path('/tmp/press-decimal')
edits = [
    (work/'decimal.zip', 'changed-score.zip', 'items/ITEM_0001.xml',
     b'map-key="C1" mapped-value="0.1"', b'map-key="C1" mapped-value="0.100000001"'),
    (Path('examples/field-notes.zip'), 'changed-min.zip', 'items/ITEM_0002.xml',
     b'max-choices="0"', b'max-choices="0" min-choices="2"'),
]
for source, result, target, old, new in edits:
    with ZipFile(source) as reader, ZipFile(work/result, 'w') as writer:
        for member in reader.infolist():
            data = reader.read(member)
            if member.filename == target:
                assert data.count(old) == 1
                data = data.replace(old, new)
            writer.writestr(member, data)
PY
python tools/player_check.py /tmp/press-decimal/changed-score.zip /tmp/press-decimal/decimal.csv --cache /tmp/press-player -o /tmp/press-decimal/wrong-score.json
python tools/player_check.py /tmp/press-decimal/changed-min.zip evidence/responses.csv --cache /tmp/press-player -o /tmp/press-decimal/wrong-min.json
```
