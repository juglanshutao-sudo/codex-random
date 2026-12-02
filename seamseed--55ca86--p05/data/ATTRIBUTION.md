# 波形的来源和使用许可

**GEOFON Data Centre (1993), GEOFON Seismic Network, GFZ German Research Centre for Geosciences. DOI 10.14470/TR560404.** GE 台网采用 Creative Commons Attribution 4.0 International。署名、许可链接、DOI 与改动说明随波形和衍生样本一并保留。[数据集注册页](https://doi.org/10.14470/TR560404) · [CC BY 4.0 许可](https://creativecommons.org/licenses/by/4.0/) · [DataCite 权利字段](https://api.datacite.org/dois/10.14470/tr560404)

2026-12-02 从 GEOFON 的 FDSN dataselect 服务取得 GE.WLF、空 location、BH? 的 2024-05-01 00:00:00 至 00:03:00 UTC 波形。服务按完整数据记录返回，文件两端可超出这三分钟。保留原响应 data/ge-wlf.ms2，随包保存 DOI 元数据 data/network-doi.json 供离线检查 rightsList。[原始请求](https://geofon.gfz.de/fdsnws/dataselect/1/query?network=GE&station=WLF&location=--&channel=BH%3F&starttime=2024-05-01T00:00:00&endtime=2024-05-01T00:03:00)

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| ge-wlf.ms2 | 14848 | 82d5a9183174dc03f3eef136d1f64c4ff1641eeffbc2487c7722e20661ea8105 |
| ge-wlf.ms3 | 15631 | e58fb4b280b8924c802cf5c666bb0ee7e89c3620d58d1ca27676733dc355e75b |

**改动记录**。tools/repack.c 使用 libmseed 3.1.9 将 29 条 Steim-2 观测记录重新封装为 miniSEED 3，每条重读、校验 CRC、解压并比对 SID、起点、采样率和所有整型样本。各记录边界保留。完整日志在 evidence/v0/libmseed.txt。demo/scenarios 中的文件按文件名分别删除、重复、换序、翻转载荷一位或改一条记录的采样率，均为人为生成的工作演练材料。tools/scenarios.py 给出每项操作。[libmseed](https://github.com/EarthScope/libmseed/tree/v3.1.9)

程序代码使用 MIT 许可，见 ../LICENSE。上面的 CC BY 4.0 条款适用于台网观测及其衍生文件。
