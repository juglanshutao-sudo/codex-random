# P06 纸条断点 · 首轮独立实用评审

评审人 `/root/secondbench`，冻结提交 `9cb47fe31a1161d9a0dfaeafe2361f9c0954f12e`，项目 `strip-break--e4635f3d--p06`。按 Git 树逐一核对 32 个文件后在独立临时目录运行，使用 Python 3.12.14 标准库。数值和操作评审与已有桌面、窄屏盲审分开。本轮结论为需要修复。正常批次可以完成，现场异常记录可能挡住整批复核。

## 实操与制品

测试员导入 bench 的三个试条，给 MD-01 的原七个样点追加同位移的装置读数 (3.7 mm, 80 N)。通过 CLI 先看原始峰，再依据现场记录缩小搜索区间，并分别记录夹口失效、预载起点。下列是实际执行的操作，路径用工作目录相对名称表示。

```sh
python3 -B strip.py import input --batch 复核台 --out s0.json
python3 -B strip.py inspect s0.json MD-01 --samples
python3 -B strip.py review s0.json MD-01 accept --end-search 7 --fracture 7 --note 已核对首次拉断 --out s1.json
python3 -B strip.py review s1.json MD-02 reject --note 夹口记录 --out s2.json
python3 -B strip.py review s1.json MD-02 reject --reason 夹口 --note 夹具端失效 --out s2.json
python3 -B strip.py review s2.json CD-01 accept --start 2 --note 现场预载 --out s3.json
python3 -B strip.py export s3.json packet
python3 -B strip.py inspect packet/session.json CD-01 --samples
python3 -B strip.py export packet/session.json again
```

- 初看 MD-01 的峰为 80 N。人工选前七点后，首次平顶峰为第 4 点、30 N。独立手算峰前功为 30 × 3 / 2 = 45 N·mm；报告为 0.045 J、2.000 kN/m、峰值处伸长 1.66667%、TEA 16.66667 J/m²，人工断裂处另列 2.05556%。同一位移的额外采样仍在复开的档案里。
- CD-01 从第 2 点的 1 N 预载起算，梯形面积 61.35 N·mm，TEA 22.72222 J/m²。不同单位的 MD-02 为 1.4 kN/m。排除后 MD 组由 n=2、平均 1.7、样本 SD 0.424264 变为 n=1、平均 2.0、SD 空白。retests.csv 唯一一行为 MD-02，保留方向、现场描述、原因与裁决说明。
- 缺 `--reason` 的重测命令退出 2，未占用输出文件名；补原因后在相同目标成功。三个裁决和五份文件均可复开，二次导出逐字节相等。将旧 session 中批次名改动一个字段而保留原摘要，inspect 返回 2。
- 用 `strip.py import examples/published --batch 发表图 --out pub.json`、`strip.py export pub.json published` 重建文献示例。读取 specimens.csv 得到 MD 34.580645 MPa、494.47733 J/m²，CD 17.290323 MPa、513.44767 J/m²，断裂应变均为空。原研究图的每方向只有一条图线，厚度取设计值；本例支持方向排序和图线复算。它不能量化车间的重测率、现场节时或单根纸条的分散性。[Kitamura 等，图 4 与表 2](https://zenodo.org/records/15439345/files/ZHA81074.pdf?download=1#page=5)

## 挡住实用流程的两组输入

1. 在原始 bench 的 MD-01 七点后依次追加 `MD-01,0,0`、`MD-01,3.8,40`。此时首七点仍是完整的拉伸与卸载。执行 `strip.py import input --batch cycles --out cycles.json`，返回 2，提示“MD-01 峰前位移在样点 8 回退”。文件未生成，因此用户无法执行文档提供的 `review --end-search 7` 来排除装置复位后的二次加载。验收要求从正常导入入口为该试条指定或补选一个窗口，保留原九点及决定依据，重开与报告恢复 30 N、0.045 J。
2. 将原始 bench 中 MD-02 的所有五个负载改为 0，保留其有效位移、明确的夹口异常现场描述及其余两根正常曲线。导入返回 2“起算点后缺少有位移的正峰值”。此类已有数列且完整失败的记录应允许记入重测。验收要求可以明确登记这根试条的失败原因，组内有效指标数仅计可计算者，导出保留其原始数列和重测行，其余两根照常可审。对于无注册编号、缺列或无效单位的结构错误仍应定位错误。

## 三项参照与差距

- ZwickRoell 给出 ISO 1924-2 的 180 mm、20 mm/min 与另一方法的 100 mm、100 mm/min；testXpert 可按标准程序记录与计算统计、TEA。本项目可保存夹距与速度并分组，依赖外部仪器提供实际夹持条件，未做仪器控制与标准认证。[ZwickRoell](https://www.zwickroell.com/industries/paper-cardboard-tissues/paper/dry-tensile-test/)
- Smithers 的实验室服务列出 kN/m、以定量归一的 Nm/g、曲线面积及 J/m²，说明认可检测的标准范围。逐条报告在相同单位下可回查首峰积分和修订依据。实验室的调湿、取样与重复性保障仍由用户负责。[Smithers](https://www.smithers.com/industries/packaging/manufacturers-and-users/packaging-materials-testing/paper-testing-physical-properties/tensile-properties)
- TestResources 用 MD、CD 两根纸条说明强度和吸能可能有相反排序。发表图示例在自己的数据上复现了这种排序。其零载失效记录无法进入批次是比缺少更多派生指标更直接的实用差距。[TestResources](https://www.testresources.net/applications/standards/tappi/tappi-t-494-tensile-testing-of-paper)
