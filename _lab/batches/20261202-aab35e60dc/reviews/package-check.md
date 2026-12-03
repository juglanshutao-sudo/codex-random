# 批次 20261202-aab35e60dc 发布前项目包核查

核查者 /root/integrity。范围为 `/workspace/finish-aab35e` 的 P01–P16。检查时分支 HEAD 为 `7ebb0b74c4048edc12286f26c1701de47d47b967`，工作目录内另有 P01、P04 正在处理的终审数值修正。逐项运行均在独立临时副本完成。公共目录和最终主分支回读由批次整合者处理。

## 16 项入口实跑

Python 3.12、Node 24、Linux。下列命令各自退出 0。P04、P05、P15 的命令在临时副本生成了预期输出目录。对于浏览器作品，本表取随作品交付的交互逻辑或生成器入口。真实截图与逐个操作由各项目独立终审记录。

| 槽位 | 从项目目录执行 | 检查点 |
|---|---|---|
| P01 | `python3 booking.py scan --rho .85 --inspect 41` | 有订位与损失详情 |
| P02 | `python3 lab.py point --case square --x 2 --k 20` | Python 入口可调用 Node，输出两条程序轨迹 |
| P03 | `python3 matching.py examples/shift.json --edge 0 0` | 自带班次可查单项资格 |
| P04 | `node cli.js case --out below --fm 5` | 生成 below 文件夹 |
| P05 | `python3 -m bcf_rounds examples/buildingSMART/assignment-before.bcf examples/buildingSMART/assignment-after.bcf --out agenda` | 扫描随包两份原始资料并生成议程 |
| P06 | `python3 sfzpack.py scan examples/library Keys/Studio.sfz` | 入口名与库相对路径有效 |
| P07 | `node leafcast.cjs inspect examples/two-leaf.json` | 默认掩模样例可核算 |
| P08 | `node batchwater.cjs examples/shift.json` | 返回逐盘逐仓账单 |
| P09 | `node scripts/verify.js` | 三套数值纸样可验 |
| P10 | `node tests/selftest.cjs` | 游戏与传承逻辑可重放 |
| P11 | `node scripts/stage-regression.cjs` | 节拍及姿态检测可跑 |
| P12 | `node scripts/trace-mat.js` | 双态位置及底板核查可跑 |
| P13 | `node cli.cjs show` | 默认曲显示声部与时值 |
| P14 | `node terminal.cjs 4 high` | 第四幕险救走位实际重播 |
| P15 | `python3 rights.py demo --out demo-report` | 生成演示审阅目录 |
| P16 | `node cli.js --demo` | 实际运行演示班次 |

## 文件与文档

- 对核查时的项目目录遍历 Markdown 的普通内联链接与 HTML 的 href/src。扣除外部 URL、片内锚点和动态代码，共 247 个本地路径引用，全部能在磁盘解析。四项探索的 README 均给出“在声明范围内获得支持”及对应条件。
- 对 Git 索引内限定前缀核对 523 个文件，总计 24,436,170 字节。未见跟踪的 pyc、__pycache__、node_modules、临时日志、备份或私钥文件。最大单文件为雾屿及苇湾的纸包 PDF，均小于 1 MB。
- Poppler 逐个打开 12 份交付 PDF。P07 样张、P09 三件纸样及浏览器打印件各 1 页；P10 两港各 10 页；P11 两份手谱及合谱各 6 页，练习卡、桌垫各 1 页。Python wave 可解析 6 份 WAV，每份帧数均大于 0。还核到 3 份 OBJ 与 3 份 MIDI。
- 另外报告了四处面向读者的说明更新。P03 的浏览器脚本已经输出班表、缺员与结构各两张，旧说明只数了四张。P04 固定声明的检查条数滞后于当前代码。P09 的实际浏览器证据已在 evidence/v3，原说明只记运行条件。P11 的受管理 Chrome 可能封锁 file://，复验命令支持用 P11_BASE_URL 指定本地 HTTP。它们均已通知整合者处理。

本次覆盖源码包的可用入口、样例、媒体结构与相对路径。完整玩法、研究结论、跨平台收件与实体实验范围见各专项终审和批次回执。
