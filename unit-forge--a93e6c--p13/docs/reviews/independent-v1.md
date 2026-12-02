# Unit Forge 独立运行评审

评审对象为 20261201-a93e6c-P13，评审人 /root/review_runtime，2026-12-01 UTC。用 git archive 从提交 0a4adfbb4153a2ca20b6f33bc91729edb84bf5f5 的 unit-forge--a93e6c--p13 目录单独解包。Linux 6.18.64 x86_64、Python 3.12.14，仅标准库。读了 unit_forge.py 的词法、优先级解析、整程序输出和两种 CLI 入口，以及 quantities.py 的七维表示、点与差值运算和单位投影。自构输入、保存的输出均在临时目录。

**结论**　热工算例、仿射加减规则、绝对零度、精确物理单位运算、错误定位与失败后恢复通过。数值边界有两处可复现的规格差异。

## 独立验证

项目目录执行 `./verify.sh` 退出 0，8 项测试通过，tankless.json、bad-load.txt 与新输出逐字相同。独立十进制复算的 5 项误差均为 0。65 °F 入水、105 °F 出水、2.0 gpm 与 DOE 指南 PDF 第 25 页附录 A 的淋浴算例一致。11.7375805391 kW 用项目给定的密度、比热计算；原指南给出的是温升和流量需求。[DOE 指南附录 A](https://www1.eere.energy.gov/buildings/publications/pdfs/building_america/measure_guide_tanklesswh.pdf#page=25)

自构 7 行程序用 degC(.01) 和 K(302.9146) 得 29.7546 dK；给低温点加回该差值得 85.57628 °F。另得 1 kWh / 120 min = 500 W，-2^2 + 2^-3 = -31/8。与独立 Fraction 公式逐项相等。同一输入用 stdin、文件运行 --json，输出逐字相同，落盘后重开仍含精确数和正确源行。NIST §8.5 给出 273.15 K 的坐标偏移及等数值的摄氏、开氏温差，示例温差亦为 29.7546。Pint 记录了点减点的 delta 行为，Numbat 提供变量、单位与自定义函数等通用语言能力。此项目实现固定单位和标量有理数，覆盖所测范围。[NIST §8.5](https://www.nist.gov/pml/special-publication-811/nist-guide-si-chapter-8) · [Pint 温标文档](https://pint.readthedocs.io/en/stable/user/nonmult.html) · [Numbat 教程](https://numbat.dev/docs/tutorial/)

`degF(-459.67)` 恰为 0 K。在该边界减 1 dF 退出 1，错误指向减号；改为加 1 dF 得 −458.67 °F。把 1 dF 减 K(1)、把 K(1) 投影到 dK、将牛顿与焦耳相加、过大的幂都产生有跨度的诊断。即使先执行有效 show 再出错，stdout 仍空。无效 UTF-8 退出 2。同组日志包含完整运行命令、输出与自构脚本。

## 问题

- **低，科学记数法前导零。** 将 `show 1e0001` 经 stdin 传给 `python -B unit_forge.py --json`，结果是 E_LIMIT，而指数数值为 1。unit_forge.py 第 76 行还限制指数最多三位数字；文档只给出绝对值至多 300。可按数值解释前导零，或列出拼写上限并使诊断说明该条件。
- **低，显示投影的精确数上限范围不明。** `show 1e300^5` 正确命中内部 4096-bit 限制，`show 1e300^4 -> [(mm/m)^32]` 却成功输出 1E+1296，JSON 中精确整数的分子为 4306 bits。由于 quantities.py 的 Unit.read 直接返回 Fraction 而不创建 Quantity，转换发生在受限量值之外。若对外坐标也应有限，建议统一检查；若只限制 SI 内部值，文档宜明确投影例外。该例计算的数值正确。
