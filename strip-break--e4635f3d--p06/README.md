# 纸条断点 · Strip Break

供纸品测试员复核恒速拉伸记录的离线工具。逐条查看载荷、预载起点、峰前面积与峰后卸载，并根据试验员观察裁决夹口破坏或打滑。导出同一测试条件下 MD、CD 的逐组结果和重测清单。可从报告包恢复原始曲线及历次裁决。

**查看成品**　[复位与零载荷异常报告](evidence/demo/mixed/report.html) · [回收纸板两方向报告](evidence/demo/published/report.html) · [含夹口断裂的台架报告](evidence/demo/bench/report.html) · [重测清单](evidence/demo/bench/retests.csv)

## 开始复核

在本目录运行，Python 3.10+。正常导入、判断及导出只用标准库，实测 Python 3.12.14。输出文件或目录应使用新名称，每次复核均保存为新版本。

```sh
python strip.py import examples/bench --batch 纸条台架 --out 批次.json
python strip.py inspect 批次.json MD-01 --samples
python strip.py review 批次.json MD-01 accept --fracture 7 --note "试验记录在第七点标注断裂" --out 初审.json
python strip.py review 初审.json MD-02 reject --reason "夹口断裂" --note "试验员补记夹口位置" --out 复审.json
python strip.py review 复审.json CD-01 accept --start 2 --note "从记录的预载位置起算" --out 终审.json
python strip.py export 终审.json 纸条报告
python strip.py inspect 纸条报告/session.json MD-01 --samples
```

打开生成的 report.html 可看分组表和逐条曲线。samples 的编号从 1 起算。--start 确认初始位移，--end-search 确认搜索最大力的末点（0 恢复全长）。记录在所选窗口之后的装置复位、二次加载可用该选项排除，原轨迹仍在档案中。--fracture 要求有现场记录，可用 0 清除。status 可取 pending、accept、reject；reject 须填重测原因。修订过的状态、原因及样点边界留在 session.json 的 history。源文件有误时程序提示行或试条编号，修正 CSV 再执行导入；输出文件名若已存在会提示改名。

## 失效试条与二次加载

导入会逐条保留全零力、没有完整加载段以及回程后再加载的数列，并列出暂不可计算的数量。输入表结构、单位、非法数字及未知编号仍会定位报错。先用 inspect 的 --samples 看采集顺序，再以现场记录选择窗口或记录重测。尚无有效加载段时抗张强度、吸能和峰值处伸长留空，分组均值按各自有值的记录计数。手工标记的断裂样点独立存档；只有观察记录能够确认断裂。

[混合案例](examples/mixed) 为人工故障演练，三份原始记录中的 MD-01 在第 7 点断裂，第 8 点夹头回到 0 mm，第 9 点又上载至 40 N。原始最大读数发生在另一加载过程。MD-02 的五个力读数全部为零，CD-01 含 1 N 预载。可直接从初次导出包继续裁决。

```sh
python strip.py import examples/mixed --batch 故障复核 --out 故障.json
python strip.py export 故障.json 待审包
python strip.py inspect 待审包/session.json MD-01 --samples
python strip.py review 待审包/session.json MD-01 accept --end-search 7 --fracture 7 --note "试验员记录位置与夹头复位一致" --out 已选窗.json
python strip.py review 已选窗.json MD-02 reject --reason "载荷通道无响应" --note "保留全零原始记录并检查传感器" --out 已排除.json
python strip.py review 已排除.json CD-01 accept --start 2 --note "从实测预载位置起算" --out 已复核.json
python strip.py export 已复核.json 故障复核包
```

选窗后 MD-01 的首次峰为 #4（3 mm、30 N），人工断裂为 #7（3.7 mm、0 N），#9（3.8 mm、40 N）仍能在报告关键样点表和复开档案读出。MD-02 进入带原因的重测清单，五个点都保留；MD 抗张强度的剔除前有效 n 和纳入 n 均为 1。报告顶部给出总记录数、可计算数与裁决状态。因现场夹口破坏而拒收的曲线仍可能可计算，见独立的 bench 演练。[异常批次桌面](evidence/mixed-desktop.png) · [窄屏关键样点](evidence/mixed-narrow.png) · [零载荷重测](evidence/zero-narrow.png) · [批次总览](evidence/mixed-summary.png)

## 自带数据与格式

复制 [bench](examples/bench) 的两个 UTF-8 CSV 作为模板，执行 import 时给出目录。支持带 BOM 的文件和标准引号转义。可选 source.txt 写明批次来历与授权，内容随档案进入导出报告。

- specimens.csv 每根一行，id 唯一；direction 为 MD 或 CD。method 填方法或条件协议标识，同组应出自同一材料与批次。x_unit/y_unit 支持 mm、um、m 配 N、mN、kN，width_mm 与 span_mm 必填。% 配 MPa 为图线模式，thickness_mm 必填。grammage_g_m2 用于两个指数；其余环境条件可按已知信息填写。空白输出显示为“—”。
- curves.csv 每行 id、extension、load，每根试条保留采集顺序，可交错不同编号。单位取自该试条清单。峰前允许相同位移。峰前回退会将该记录置为待选窗，保留各样点；峰后允许回程。打印曲线横轴保留输入单位，标准化汇总使用表头所列单位。
- 输出 specimens.csv 含裁决和每根曲线的测量值；groups.csv 按方向、方法、曲线类型、夹距、宽厚、定量、速度、温湿度分组。all 包含待审及剔除试条，accepted 只含已纳入数据。每项均值依据独立有效 n，样本 SD 需 n ≥ 2。retests.csv 保留试条编号、方向及观察依据。功或断裂应变缺测不会进入相应统计。session.json 还含输入文件摘要。

## 物理口径与实测

力–伸长记录取选定窗口中首次达到的最大力。强度以峰力除以宽度，N/mm 数值等于 kN/m。峰值处伸长百分数按峰位移减起始位移，除以夹距再乘 100。峰前功按实际采样间距做梯形积分，N·mm 除 1000 得 J；TEA 以初始试条平面面积归一。保留起点的真实预载。采集到零力的点可能出现在失效之后，断裂样点仅由人工录入。应力图模式以应力乘名义厚度得强度，TEA 取以无量纲应变积分的应力乘厚度并换算 J/m²。

| 记录 | 峰载荷或应力 | 峰值处伸长 | 强度 | TEA | 断裂伸长 |
|---|---:|---:|---:|---:|---:|
| 台架 MD-01，夹距 180 mm、宽 15 mm | 30 N | 1.6667% | 2.000 kN/m | 16.6667 J/m² | 2.0556% |
| 发表图 MD，244 个图上读点 | ≈34.58 MPa | ≈2.20% | ≈34.6 kN/m | ≈494 J/m² | 缺测 |
| 发表图 CD，364 个图上读点 | ≈17.29 MPa | ≈3.96% | ≈17.3 kN/m | ≈513 J/m² | 缺测 |

台架 MD-01 峰前功 0.045 J，第二根试条按模拟现场记录剔除后，MD 强度均值从 1.7 升至 2.0 kN/m。真实纸板例来自 Kitamura 等 ICCM19 图 4 的公开曲线，纵向峰值较高，横向面积较大。正文对应峰强分别为 34.1、17.4 MPa。图上读数每像素约 0.172 MPa、0.0124 个应变百分点；平顶时首次最高像素位置受量化影响。两条图曲线缺夹距、单条原机数据与独立断裂观察。厚度为设计值，TEA 只供数值复核。所附方法、源图、重建程序和许可可用于独立查验。[数据来源及误差](examples/published/SOURCE.md) · [Zenodo 归档](https://zenodo.org/records/15439345)

## 复验

```sh
python tools/demo.py 新建演示目录
python verify.py
python tools/read_figure.py
python tools/check_report.py --screenshots 新建截图目录
```

回放通过真实 CLI 重建三个报告包，再复开导出比较全部五个文件。verify.py 另检验 250 条非等距曲线、峰后尾部、更正错误输入、剔除、只读恢复及结果摘要。图像重提取需要 Pillow 13.0.0；从原 PDF 抽图时验证了 PyMuPDF 1.26.6。可选浏览器检查使用 Playwright 1.62.0 和 Chromium 156，--chromium 可指定可执行文件。桌面 1280×900、窄屏 390×844 通过 SVG 展示、横向溢出和键盘展开实测。[验证日志](evidence/verification.txt) · [桌面截图](evidence/desktop.png) · [窄屏截图](evidence/narrow.png)

## 参照、适用范围与参与

- ZwickRoell 给出 ISO 1924-2 的 180 mm 夹距与 20 mm/min、1924-3 的 100 mm 与 100 mm/min。这里将速度和夹距写入统计分组，夹具夹持与仪器控制由实验室负责。[ZwickRoell](https://www.zwickroell.com/industries/paper-cardboard-tissues/paper/dry-tensile-test/)
- Smithers 提供按受力曲线报告抗张强度、延伸和吸能的实验室服务。本工具的交付增加逐条面积边界与重新开档；实验室调湿、抽样与质量体系仍需另行建立。[Smithers](https://www.smithers.com/industries/packaging/manufacturers-and-users/packaging-materials-testing/paper-testing-physical-properties/tensile-properties)
- TestResources 用同纸不同方向解释强度、伸长与吸能排序可能不同。报告把指标并列，并列出每一组有效样本数、原始轨迹及人工剔除依据。材料差异、重复试验的分散性和仪器校准记录需由实验室提供。[TAPPI T494 应用说明](https://www.testresources.net/applications/standards/tappi/tappi-t-494-tensile-testing-of-paper)

ISO 1924-2:2008 公开范围涉及恒速 20 mm/min 的纸和纸板。发表图研究使用 1 mm/min 及应变计；该例属于研究曲线复核。未进行真实产线部署、批次工时测量或标准认证。[ISO 1924-2](https://www.iso.org/standard/41397.html)

批次 20261202-e4635f3d，序号 1870，P06，类别 C。负责人 /root/p06 负责研发、图线核对、端到端测试。/root 负责立项及批次集成，/root/p05 参与独立选题复核。/root/secondbench 进行了首轮独立实用复核；独立截图意见见批次 P06-visual。项目运行不依赖仓库索引或服务。
