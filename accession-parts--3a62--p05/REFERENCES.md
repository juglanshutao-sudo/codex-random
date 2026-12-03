# 需求与实现对照

资料均于 2026-12-02 实际打开阅读。样袋、台账代码与测试是本项目自编；不含第三方代码或机构真实档案。

|资料与来源|实际观察|本项目取舍|
|---|---|---|
|[Rockefeller Archive Center, Digital Transfer Guide](https://docs.rockarch.org/digital-transfer-guide)|超过 2 GB 且可拆的包应分袋，两项标签联结。传送端要求序列化，并按本馆 Profile 校验。指南列出 SHA-256 和 SHA-512。|接收员先在可信位置解包，再将目录送检。此处只实现独立的接收子流程。|
|[SFU Archives, DART data entry guidance](https://www.sfu.ca/archives/digital-preservation/dart/dart-data-entry-guidance.html)，页面标明 2024-06-12 更新|多个包共用档案馆给出的移交编号，填写分子/分母；外部标识可以为空，也可能指发送方的整个移交。|允许两袋共用外部标识，用接收方的 sender、组号、序号归位。单包免填 Bag-Count 的情形不进入分袋台账。|
|[RFC 8493](https://www.rfc-editor.org/rfc/rfc8493.html#section-2.2.2)，2018-10；版权与再利用条件见 RFC 内的 IETF Trust 声明|2.2.2 定义 N of T 及问号，建议组号在发送方范围内唯一；2.1.3、2.2.1、3 分别说明负载、标签清单与完整性。RFC 允许部分字段重复。|覆盖每种支持的清单与每个实际负载文件。台账明确要求组号与序号，歧义字段拒收。|
|[Library of Congress, bagit-python](https://github.com/LibraryOfCongress/bagit-python)，[打包声明](https://github.com/LibraryOfCongress/bagit-python/blob/main/pyproject.toml) 标为 Public Domain|全量 validate 可检查单包缺失、意外文件和摘要；fast 按结构和 Oxum 快检。已用 PyPI 1.9.0 的 validate() 对本项目四次输入实测。|三次单包成功包含同一袋的重传。到件簿复核内容后保存序号、已知总数与历史收据。详细输出见 evidence/bagit-result.json。|
|[APTrust, DART](https://github.com/APTrust/dart)，仓库列出 BSD-2-Clause|按照 Profile 建包并上传，面向缺少专门技术资源的交存机构。本次读说明及 SFU 实务指导，未安装客户端。|到件簿接续交存后的收件环节，保存多次本地接收情况。|
|[NIST, multibag-py](https://github.com/usnistgov/multibag-py)|Multibag 是附加 Profile，用于逻辑聚合拆分、合并及非破坏性增补。阅读了 README 和顶层文件目录；仓库顶层未见独立许可证，README 中的公有领域说明指向所用的 bagit-python。|本项目读取普通 BagIt 两个分袋标签，逐次判断到齐、重传与矛盾。未执行该实现，未移植其代码，也不解释 Multibag 重组顺序和版本。|

机构指南直接记录的是分包和填写规则。接收方跨日漏号、重复件导致误结案是据此推导的工作流风险，没有机构事故统计、访谈、部署或背书。实测只使用随项目提供的两个示例与损坏副本。

可选对照复现（产品及测试只依赖 Python 标准库）：

```sh
python -m venv /tmp/bagit-reference
/tmp/bagit-reference/bin/pip install bagit==1.9.0
/tmp/bagit-reference/bin/python -B evidence/compare_bagit.py
```
