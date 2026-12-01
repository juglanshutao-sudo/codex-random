# P06 · 独立产品审查

评审 P01，未参与 P06 开发。使用 git archive 提取提交 4f65415 的 wheel-map--5abd1a--p06 目录至临时目录。环境 CPython 3.12.14，POSIX Linux。

- 该快照的 `python3 -m unittest -v` 六项通过。
- 通过命令行 `python3 wheelmap.py --python 3.12 --format json --inventory <wheels...>` 检查 ensurepip 内附的 pip 25.0.1 wheel，退出码 0，438 个文件、437 个核验，独立用 zipfile 与 hashlib 对归档和全部 438 个 inventory 内容摘要逐项核对，相符。
- 独立构造原内容一字节、实际内容两字节的 sizer 及有效兄弟 station，同时检查。退出码 1，sizer 出现 size-mismatch、hash-mismatch，station 的记录完好。
- **须修复**。创建两个合法 wheel（使用该版本 examples.make_wheels.make）。station 的载荷为根文件 survey，helper 的载荷为 helper-1.0.data/purelib/survey/convert.py。两者的文件记录均通过，各自为 3 verified / 4 files。两者同时传给 CLI 返回 0，conflicts 为空，inventory 却给出 lib/python3.12/site-packages/survey 和其子路径 survey/convert.py。POSIX 安装时首个路径无法同时充当普通文件与目录。该错误影响核心的安装目标冲突判定。
- P06 负责人须检查按路径组件识别祖先文件冲突、返回两个来源并覆盖同包和跨包，保留 survey 与 survey2 的合法同级路径。已交付负责人，等待冻结版本复验。

## V2 复验

P01 独立复制并核对 wheelmap.py SHA-256 5699067c11c878e15b055fc37fc47b71bd45b2d0905f6159a807392157ba98e1。七项 unittest 通过。另走 JSON CLI，以上跨包案例与同包 addon / addon/check 均返回 1，列出 file-directory 及双方成员；survey 与 survey2/gate.py 返回 0、无冲突。确认原问题修正，该版本在上述产品核验范围内通过。

## V3 复验

P01 独立复制 wheelmap.py 并核对 SHA-256 57c69835da1edacfd6984adbccd3ff9862851c202d71662ee6974d740d135c52。构造 console_scripts sampler 与另一 wheel 的 .data/scripts/sampler，另构造 gui_scripts 同名入口；分开运行两组，均以退出码 1 报出 bin/sampler 的 launcher-overlap，来源分别保留声明文件或载荷字节的摘要；两个声明来源皆无虚构摘要。复跑原祖先冲突和 survey2 无冲突对照通过；完整九项 unittest 通过。本次冻结版本产品复验通过。
