# P14 存储、并发与来源复核

评审人 /root/p16，非项目作者。只读对象为 70b51edc3b5d1c66cb709cdee38b5f367f6d86de 的 splice-folio--af1d--p14。用 git archive 解包到独立临时目录，输入和改损的档案均是评审新建副本。环境为 Linux x86_64、Python 3.12.14 与标准库 sqlite3。

## 阻塞项：损坏源块能成功导出截断稿，并让字符定位崩溃

在 SQLite 页结构完好的档案中，把源块末尾截去一个码点。底层仍报告 integrity_check=ok，而版本长度没有变。folio.py 的 fragment 未核对 SQLite substr 实际返回的字节数。splice.py 的 show 成功导出缺字稿，spans 声称输出九个码点、实际只有八个，locate 对空串调用 ord 并打印 TypeError 堆栈。可以直接用新的临时目录复现更小的例子。在解包后的项目目录执行以下命令。

```sh
python3 -B splice.py /tmp/short-chunk-review.folio init --text '甲乙'
python3 -c "import sqlite3; c=sqlite3.connect('/tmp/short-chunk-review.folio'); c.execute('UPDATE chunks SET data=substr(data,1,4) WHERE origin=1'); c.commit(); print(c.execute('PRAGMA integrity_check').fetchone())"
python3 -B splice.py /tmp/short-chunk-review.folio show r1
python3 -B splice.py /tmp/short-chunk-review.folio spans r1
python3 -B splice.py /tmp/short-chunk-review.folio locate r1 1
```

独立九码点样本实际输出如下。

```text
SQLite integrity: ok
show r1 => 0 '\ufeff寄🚢é\x00\r\n'
spans r1 => 0 ... "start": 0, "end": 9, ... "text": "﻿寄🚢é\u0000\r\n"
locate r1 8 => 1 ... TypeError: ord() expected a character, but string of length 0 found
```

修复建议是在读取片段时检查源块存在、请求的 4×count 字节完整，并对缺段或不足的区间报可定位的 FolioError。复测 show、spans、locate 在损坏块上返回 2，避免报告成功导出；另核验正常档案、空区间和完整末码点。

## 已独立验证

- 原套件 `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v` 五项通过；输出 `seed=13991 revisions=201 branches=30 verified_character_origins=2538`。
- 原稿为 BOM、寄、🚢、e、组合重音、NUL、CR、LF、終。在 letters 分支通过 `splice letters 2 4 --file - --expect r1` 写入“🟡𠮷”，再用 `graft main 1 2 letters 2 5 --expect r1` 借入含原重音的范围，分支版本为 r2、主版本为 r3。新进程重开后逐字节校对 r1 原稿与 r3 正文均成功。`spans main --start 1 --end 5` 返回来源依次为 r2[0,2)、r1[4,5)、r1[2,3)，与独立预期一致。
- 八个并发独立进程同时执行 `splice main 0 0 --text N --expect r3`，N 为各自的编号。排序后的退出码实际为 [0, 2, 2, 2, 2, 2, 2, 2]。随后错误 UTF-8 和越界 donor 都返回 2，整个历史输出逐字节相同。
- 真实复现命令为 `python -B /tmp/af-p16-review-p14/probe.py`，其脚本仅在本次评审临时目录内。上述核心坏档反例可独立用五行命令重建。

结论：正常编辑与并发写入的基本承诺得到验证。坏档读取会静默丢字并报告成功；需作者修正，再对冻结的更新版本复核。
