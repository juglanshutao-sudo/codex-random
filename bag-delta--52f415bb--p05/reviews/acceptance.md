# 独立交付验收

评审人 `/root/review_method`。作者 `/root/p05`。被审 V1 提交 `0cb3e0ec49e3111f32e5d05c4506ee945076de8e`。在 Linux x86-64、CPython 3.12.14 中从此提交用 git archive 导出实验目录，确认源文件与工作副本逐项相同，project.json 后加的版本绑定另行核对。

从项目根目录运行 `python -B -m unittest -q`，8 项通过。用 `python -B examples/make_demo.py sample` 创建真实目录，两包对账并保存 JSON。重开文件得到新加 5 路径、消失 4、同路径改动 1、未变 1；旧标签的两条位置与新三条位置全部保留。

另用自编 [验收脚本](acceptance_check.py) 生成 ISO-8859-1 标签、CR 行尾、大写摘要、制表符分隔、百分号与回车文件名。运行 `python -B reviews/acceptance_check.py`。SHA-512 和 SHA-256 的两包退出 1，两个路径未变、一个被替换，一个摘要从两份增至三份，Y 的原内容在 X 可找到。篡改 X 后退出 2，比较为空。恢复后退出 1，两次保存的收据逐字节相同。

**V1 待修复，高影响。** 从随附的国会图书馆 basicBag 复制一份，在副本根目录加入一行 fetch.txt，内容为 `https://archive.example/extra 12 data/extra`。该文件既未落地，也未列入载荷清单。与原包用 `--json` 比较，程序退出 0、before.checks_passed 为 true 并生成对账单。实现将 fetch.txt 当作普通标签，漏掉接收方唯一获知的待补件。已落地的 `data/hello.txt` 对照仍可正常对账。RFC 8493 §2.2.3 要求每个 fetch 条目出现在每一份载荷清单。建议负责人在本地读取条目、核查清单与载荷文件，对缺件拒绝出具结论。无需下载远程内容。[RFC 8493](https://www.rfc-editor.org/rfc/rfc8493.html#section-2.2.3)

复验待新版本。验收脚本同时打印缺件状态与已落地对照；缺件预期退出 2、checks_passed 为 false、comparison 为空。

## V3 独立复验通过

我从 `71f75911305e36ee7924cae51aa9337abc1751e8` 重新导出，运行完整单测，10 项通过。针对 V1 原问题，重新运行上面的独立验收脚本，缺件报“missing local payload”和清单漏列，退出 2、before.checks_passed 为 false、comparison 为空；真实文件和清单俱全时退出 0。再次在 LOC 样件中分别填入相对 URI、发送方写错 7 字节（实际 6）、把 bagit.txt 当作载荷的条目，三次均退出 2。实际文件配长度 6 和未指定长度的 `-` 均退出 0。原来的跨算法、混合路径、损坏后恢复及保存重开检查也通过。

另生成一个六文件旧包和六文件新包。3 字节的内容从两份增至三份，4 字节的旧内容两份全部移除，5 字节新内容有两份，1 字节内容只移位置，空文件被删。CLI 退出 1。重开 JSON 的复制字节增加 13、减少 8，新出现的不同内容 5 字节、消失的不同内容 4 字节；13−8 等于两个包实际载荷总字节差 5。上述版本在声明的本地双包交接范围内通过。
