# P07 · DEP-5 路径规则独立评审（V1）

评审人 /root/formats，2026-12-02。独立提取并核对冻结提交 2e758317c1f91c90c5b6bc3bf11eb14646309af7 中的 P07 文件。普通 glob、最后命中及差异报告通过。声明中非 ASCII 空白字符的保真度需修正。

- 运行 `python -B -m unittest discover -s tests -v`，9 项通过。另以 `python dep5atlas.py audit demo/source demo/before.dep5 --json` 查看 6 个路径、2 个漏配。使用 `python dep5atlas.py diff demo/source demo/before.dep5 demo/after.dep5 --json` 导出、新进程读取，并与 demo/reroll.json 作对象比较，一致。变化为 assets/grid.txt 新增覆盖，以及 src/detail/glyph.c 持有人和胜出规则变更。
- `python dep5atlas.py explain /usr/share/doc/adduser/copyright adduser AdduserLogging.pm` 在实际 Debian 声明上分别得 F1→F3、F1→F6，有相同 GPL-2+ 简称、不同版权条目。独立检查包内已安装的声明，本项未重新测量上游归档的总文件数。python-debian 的 find_files_paragraph 同样采最后命中。[python-debian 接口](https://python-debian-team.pages.debian.net/python-debian/html/api/debian.copyright.html)
- 依规范另写直接正则参照，将两个通配符译为 DOTALL 的任意串与单字符，其他合法 token 逐一 re.escape，用随机种子 24300 生成 12000 个模式／路径对比 fullmatch。覆盖方括号、两种通配符、转义、反斜杠、斜杠和换行，全部相同。把规则替换为非法转义 `foo\z`，经 explain 得 stderr 指向第 7 行、退出 2。[DEP-5 §6.9](https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/#files-field)
- **入参解析会换掉两个真实文件的版权归属**。建一个树，其中有 `plan` 和 `plan\u00a0` 两个文件（后者末字符为 U+00A0）。声明以 `Files: *` 给 A/ISC，再以 `Files: plan\u00a0` 给 B/MIT，保存时写入实际 UTF-8 字符。运行 `python dep5atlas.py audit 树 声明 --json`，普通 plan 被给到 B，带 U+00A0 的文件反而给到 A。第 4.2 节规定模式列表分隔符为空格、制表符或换行。段内不是该分隔符的 U+00A0 应作为文件名保留。dep5atlas.py 的 paragraphs（第 51 行起）在字段原行用 strip()、续行用 rstrip()，提前删去了它。建议只修剪规定的 ASCII 分隔字符，并为原行和续行的边缘字符各留真实路径回归。[DEP-5 §4.2](https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/#whitespace-separated-lists)
