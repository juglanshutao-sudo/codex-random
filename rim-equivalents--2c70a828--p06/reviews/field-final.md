# P06 · 独立终验

评审人为 /root/p07，未参与本项目实现。2026-12-03 从候选提交 `539d3efe7174fbe34ac64f6115207e6a1ff52ecd` 的项目树提取隔离副本，使用 Linux / Python 3.12.14 执行。受审项目为 20261202-2c70a828-P06。

## V1 来源意见已修正

把上轮独立从 ADS 下载的原始 57 行 CSV 与候选附带的文件作字节比较，一致。SHA-256 `bc4b900ab57067bfb81e243717169a14c68d94151ef36845f8ecca3b07fb9e96`。从项目目录执行 `python3 -B evidence/check_claverham.py` 或传入独立副本，核对 30 个罗马／晚期史前记录共 51 片、1153 g、0.92 EVE，与发掘报告 48 片、1116 g 的差异为 3 片、37 g。表 B1 缺少的两条胎质标签对应原表第 30、50 行；归类决定仍未知。将原始第二行的 EVEs 从 5 改 6 传入检查入口，状态码 2，得到 `Archive filter differs`。旧版只核对摘录的限制已解除。

执行 `python3 -B rim.py examples/claverham new-field --by fabric,form`，重新打开 report.json。样本范围随导出保留，明确 Date=Roman、EVEs>0、Count=1 的选样，分列七片 295 g/0.39、九组 14 片 580 g/0.92、原档与发表口径。7/7 与最大器数 7 能追溯到这七个已选单片。scope.txt 哈希与输入字节相符。project.json 存在，所指 demo 可打开。[ADS 原档](https://archaeologydataservice.ac.uk/catalogue/adsdata/arch-6552-1/dissemination/WESTM_2023_22_Pottery_detailed.csv) · [发表附录](https://reports.cotswoldarchaeology.co.uk/wp/content/uploads/2023/12/CR1432_1-Claverham-Works-Excavation-Report.pdf#page=43)

## V3 新能力与原计数边界

重跑 V1 独立五片案例，33.3333%+66.6667%=1 EVE，前导零单元区分、跨胎质提示、零与未知、局部上限不可相加、矛盾接合的失败恢复均保持。再造一组五片：A=x/jar/20%，B=y/jar/30%，C=x/bowl/未知，D=y/jar/体，E=x/jar/0%。确认 A–B、B–C，另记可能 C–D 和异器 E–D。用 `python3 -B rim.py custom new-groups --by fabric,form` 重开 component-groups.csv，三组中的 A 分量贡献依次 0.2、0.3、空，中组同时保有两条跨界确认边；其余两组各只保留与本组相接的一条。可能和异器判断未进入确认边。五次局部出现、全局三分量、两次重复、单个跨三组分量，均与手算一致。

```text
7 sherds | 7/7 rims measured | EVE 0.39 | maximum vessels 7
5 sherds | 3/4 rims measured | EVE 0.5 | maximum vessels 3
Three-way component: local maxima 5; global 3; repeats 2; shared components 1.
python3 -B -m unittest discover -s tests -q  →  Ran 10 tests, OK
```

现场独立脚本与原始终端输出保存于评审临时目录 `umber-p06-field-final` 的 previous.py、previous.txt、final.py、final.txt。候选通过本次独立终验，适用范围为有出处的逐片登记和已确认接合。此验证无法证明实物判读正确，也不能把七个正值记录的覆盖率推广到发掘总体。
