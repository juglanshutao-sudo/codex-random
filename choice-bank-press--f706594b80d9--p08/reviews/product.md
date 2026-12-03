# P08 独立产品评审

评审任务为 create_batch / 20261202-f706594b80d9 的普通产品评审，执行人为 data_review，向 /root 报告。2026-12-03 UTC，Linux 6.18.64，Python 3.12.14。V1 提交 `31a07935b199c90dbfdcc86daf55d48542a9ba42`，项目树 `a38abe9753e93774b06c762c96de78069a808644`。先使用 `git rev-parse 提交:项目目录` 确认树对象，再从 `git archive 提交:项目目录` 提取独立临时副本，以下观察均来自该版本。

## 实际操作与参照

从相同项目目录先运行 `python press.py convert examples/field-notes.gift -o bank.zip`，再运行 `python press.py review examples/field-notes.gift bank.zip --responses -o scores.csv`。重开 ZIP、CSV，4 题 27 种作答；第二题仅选 C1 得 0.5，选 C1、C2 是满分，题名相同的题各有独立标识。`python tools/upstream_check.py SOURCE_DIR/moodle-fixture.txt` 对 4 道真实 Moodle 4.5 题的 26 个手算响应及反馈核对成功，另有 5 个题块给出明确的拒收位置。9 个自动测试通过。通过锁定的外部 XSD 检查题目结构，实际 LMS 导入仍需具体播放器验证。[QTI 3 实施指南](https://www.imsglobal.org/spec/qti/v3p0/impl)

## 发现 P08-1 · 合法作答范围核对失效 · 中

用 zipfile 读取刚生成的 bank.zip 并另存为 restrict.zip，只在 `items/ITEM_0002.xml` 的 `qti-choice-interaction` 上增加 `min-choices="2"`，原有 `max-choices="0"` 保留。第二题共有四个选项。执行 `python tools/schema_check.py --cache CACHE restrict.zip`，CACHE 为本地 10 个已核对 SHA-256 的官方模式文件，修改后的项目 XML 仍通过 3.0.1 item XSD。接着运行 `python press.py review examples/field-notes.gift restrict.zip --responses -o restricted.csv`，实际退出 0 并宣告 4 题 27 种作答全部验证；新 CSV 和未修改包的 CSV 字节完全相同。列表仍把单选 C1、C2、C3、C4 当作有效作答。输入题库允许这些作答，修改后的交互要求至少两个选项。

若交付包曾被编辑，教师可能在校对通过后才发现学生无法单选获取部分分。audit.py 读取限制时只考虑 max-choices。建议回读时比较最小与最大可选数，对不在本配置内的下限报错并阻止导出校对表。

责任人为 P08 作者，发现人为独立评审 data_review。V1 原包的生成、手算对照与回读通过。P08-1 已报协调者，待作者修正后复验。
