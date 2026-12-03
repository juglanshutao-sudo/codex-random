# 来源核查和差距（2026-12-02 查阅，2026-12-03 实测）

| 原始参照 | 观察到的用户操作 | 本次可测结果与范围 |
| --- | --- | --- |
| [ARRL VUCC 记录单](https://www.arrl.org/files/file/Awards%20Application%20Forms/VUCC/VUCC_Record_Sheet_2022.pdf)、[2026-01 规则](https://www.arrl.org/files/file/Awards/VUCC_Rules.pdf) | 按波段以格区顺序列出各格、呼号，交检查员核证。 | 练习表 7 行已排序，每行保留确认代表与首联两条线索。程序可排除日志明确记载的不合范围通联；官方地点半径、实物及审批需另行核对。 |
| [DXKeeper VUCC Status](https://www.dxlabsuite.com/dxlabwiki/VUCCStatus) | 检索已联络/已确认；查出日志写有方格、LoTW 只确认了通联的情况，回到原 QSO 复核。 | 普通日志第 4 条虽有 LoTW 标志，FN43 保留待确认。独立导入 LoTW 格式的样例能显示来源所列 FN43。V3 随本地日志接受 LoTW 原报告，逐一核对两侧唯一通联的格号交集，并追到两边记录号。帐户下载仍由操作者完成。 |
| [GridTracker2 的 Statistics 窗口](https://docs.gridtracker.org/v2.261112.3/Making-GridTracker-Work-For-You/GridTracker-Statistics.html) | 在 Logbook 按格、波段及确认来源筛选，追溯具体通联。 | 9 行格区证据中可找到 3 条 FN42 历史，首联和纸卡来自不同的呼号。本品以可筛选 CSV 代替地图浏览；无实时听台和地图覆盖能力。 |
| [LoTW 原始报告字段](https://lotw.arrl.org/lotw-help/developer-query-qsos-qsls/)、[匹配规则](https://lotw.arrl.org/lotw-help/frequently-asked-questions/?lang=en)、[VUCC 实际申请流程](https://lotw.arrl.org/lotw-help/vucc-award-credit/) | 对台签名的地点决定格区，确认、待申请和正式授予分别列出。 | 原格式 PROGRAMID 与 QSL_RCVD 一起决定字段解释。缺对台格进入待补，多格按几何关系验证。不登录服务，不认证原文件签名。 |
| [ADIF 3.1.6](https://www.adif.org/316/ADIF_316.htm)、[测试资源 §V](https://www.adif.org/316/ADIF_316_Resources.htm) | 协议样本按字节长度混用大小写、应用字段、CRLF 和解释文字。 | 实际下载的 1,054,293 字节 ADI 经程序解析出 6191 条，与官方字段统计一致。生成器分散覆盖字段，不能拼作可申奖的真实日志；全档无完整本台呼号/定位符/支持波段组合。 |

可验证的是公开流程及上述输出。需要离线完成这项核对、希望留下逐格纸卡核对痕迹，是依据流程作出的产品假设，尚未做真实操作者可用性访谈。

官方测试包没有在资源说明或归档中附清晰的整包再发行许可。复验直接取原始归档，仓库交付原创的演练输入、下面的下载步骤与复验摘要。原档及演练日志均不得上传 LoTW。

```sh
curl -fL https://adif.org.uk/316/resources -o /tmp/adif316.zip
python - <<'PY'
import hashlib, zipfile
from pathlib import Path
z = Path('/tmp/adif316.zip')
assert hashlib.sha256(z.read_bytes()).hexdigest() == '8036c8a431c28d7f324176a0cc2fbef104bad76b183dbdb0c7fbbac0cdc95cf4'
with zipfile.ZipFile(z) as archive:
    Path('/tmp/adif316.adi').write_bytes(archive.read('316/tests/ADIF_316_test_QSOs_2025_09_15.adi'))
PY
python -B research/v0.py /tmp/adif316.adi
python -B run.py list /tmp/adif316.adi
```

ADI 的 SHA-256 为 39c24578a4230c208ee53d78732cbf854a8b9378654d12ed1d8185d4da3a1e6c。官方资源版本为 2025-09-15。examples 中的练习文件由本项目独立生成，虚构呼号与通联，按 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 提供。lotw-format.adi 为单独导入练习。field-day-lotw.adi 与 field-day.adi 是用于演练部分相交、重复、来源冲突的关联样本。
