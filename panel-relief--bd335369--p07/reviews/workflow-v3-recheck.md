# P07 · V3 独立终验

评审人 `/root/workflow_audit`，未参与实现。2026-12-03 从 `6647a0e6dd69908064cf31e071af98609697e3f0` 用 `git archive 提交:项目目录` 单独导出 V3。下列 CLI 均对导出的副本及新的输出目录实际执行。

**院校回避原问题已关闭。常规连续改排通过，新底表在 256 KiB 边界尚有一项未闭。** Python 3.12.14。

## 实测工作流

```sh
python test_panel.py
python panel.py samples/school-check.json --json
python panel.py live.json --absent 梁知 --next-input > saved.json
python panel.py saved.json --absent 许嘉 --json
python panel.py saved.json --absent 许嘉 --notice > door.txt
```

- 不设置 school_ids 时，将本轮 U 拼为 UU，JSON 准确列出裁判甲、未匹配 UU 和本轮 U、V。只登记 U/V 后同一输入退出 2，指出甲的字段。显式登记外校 UU 可以保留；修正为 U 后改由乙任主席。V1 的 80 轮独立全排列重新运行，62 轮最优、18 轮无解，与 CLI 全部吻合。14 项随附测试通过。
- 在两通电话样本的内部备注加入独特文字，再用第一通电话输出的底表作为第二次输入。第二次仅列许嘉本次退出、罗菁本次接任。实际重开的门口公布单仅列房间、参赛队与新席位，内部备注和两位缺席者均未出现。预算不足或无解时试了两种导出，分别退出 4 或 3、标准输出均空；预算为 10 的 WWDC 合法表两种导出均退出 5，在标准错误提示最优性未定。

## 未闭问题和复验

**`--next-input` 成功写出自己无法重开的文件。** 以项目样本加入一个较大的有效院校登记表，两室、六人及现有约束都不变。可在冻结副本中直接复现：

```sh
python - <<'PYTEST'
import json
from pathlib import Path
d = json.loads(Path('samples/two-calls.json').read_text())
d['school_ids'].extend(f'I{i:04d}-' + 'A' * 74 for i in range(3000))
Path('registry-3000.json').write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')))
PYTEST
python panel.py registry-3000.json --absent 梁知 --next-input > registry-reopen.json
python panel.py registry-reopen.json --absent 许嘉 --json
```

原输入 249,839 字节，每个新增 ID 恰为 80 个可打印字符，符合文件和标签范围。首条 CLI 退出 0，生成的带缩进 JSON 达 265,435 字节。第二条退出 2“输入超出 256 KiB”。接到第二次改排通知时无法使用已公布底表。复验要求：同一合法输入导出的底表可直接作为后续 CLI 输入，第二次仍只通知罗菁；对任何无法保证可重开的导出须在报告成功前清楚处理。基础求解的规模界限和单次输出均不受该问题影响。
