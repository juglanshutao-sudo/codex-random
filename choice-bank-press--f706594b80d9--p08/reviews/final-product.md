# P08 独立产品终验

结论为**要求再修**。2026-12-03 UTC，由初审同一独立评审人 data_review 在 create_batch / 20261202-f706594b80d9 执行。Linux 6.18.64，Python 3.12.14。V1 记录见 [初审](product.md)。本次从统一冻结提交 `06913d1cc43da35828d44ce2e0a2ff973739f9a0` 用 `git archive 提交:项目目录` 提取临时副本，核对项目树 `fa0ce4531461383acf23d6082eaac0efa86f3234` 后运行。

### P08-1 复验

复用 V1 留存的 restrict.zip，其中第二题带 min-choices=2。执行 `python press.py review examples/field-notes.gift restrict.zip --responses -o refused.csv`，本版退出 2、输出 0 字节且未生成目标文件；它指出原题允许 0..4，包内只允许 2..4。原问题已关闭。

### V3 真实播放器实测

用正常入口重新生成题库 ZIP 和响应 CSV，并运行 `python tools/player_check.py review-bank.zip own-scores.csv --cache PLAYER --chromium /usr/bin/chromium -o own-player.json`。PLAYER 使用本机的固定 CitoLab QTI Components 9.6.2 模块，工具重新核对 SHA-256。Chromium 156.0.8078.79 的 27/27 次作答评分与反馈相符。另用 upstream_check.py 读固定的 Moodle 4.5 原始 questions.gift.txt，抽取四题，经转换、回读、官方 3.0.1 XSD 和真实播放器，26/26 通过。把原有 27 项期望对照 restrict.zip，实测 22/27；5 个失败恰为空答与四个单项作答，valid=false，浏览器无错误。13 项自动测试通过。

### P08-2 · 十进制分数引起播放器假失败 · 中

以 UTF-8 单行 `::Decimal::Which? {~%10%A ~%20%B ~%70%C ~%-25%D}` 保存为 decimal.gift。依次运行：

```sh
python press.py convert decimal.gift -o decimal.zip
python press.py review decimal.gift decimal.zip --responses -o decimal.csv
python tools/player_check.py decimal.zip decimal.csv --cache PLAYER --chromium /usr/bin/chromium -o decimal-player.json
```

转换、回读得到 1 道题、16 种作答。实际播放器检查退出 1，报 9/16、0 浏览器错误；重开 JSON，7 条差异的 valid 和 processed 都为 true。比如 C1+C2 的期望分为 0.3，实为 0.30000000000000004；C1+C2+C4 的期望分为 0.05，实为 0.050000000000000044。可见这些错误来自二进制浮点舍入。player_check 将播放器返回值转为十进制再精确比较，导致普通题库的发布检查报错。建议在远低于所支持最小分数步长的界限内比较评分，同时保留玩家原值，并验证真实评分改动和原有 min-choices 负对照仍会失败。

**本次终验要求再修。** 原有选择数缺陷已关闭，新发现的 P08-2 已报协调者，责任人为 P08 作者。当前证据涵盖单题播放器，未进行商业 LMS 整库导入。[CitoLab QTI Components](https://www.npmjs.com/package/@citolab/qti-components)
