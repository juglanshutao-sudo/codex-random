# NOAA 调查资料及派生件

来源均为美国国家海洋和大气管理局 NOAA 的 National Ocean Service 调查 D00158。两份原始 BAG 于 2026-12-02 UTC 取自公开调查目录，分别位于不同的分块和坐标参考系。目录的 Distribution Liability 明示美国境内公共领域，并以 CC0 1.0 在全球放弃可能的版权与相关权利；随项目提供原字节及校验值。调查 XML 用途限制为 “This dataset is not a standalone navigational product”。[调查及许可](https://www.ngdc.noaa.gov/nos/D00001-D02000/D00158.html) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)

| 文件 | 大小（字节） | 含义 |
|---|---:|---|
| [D00158_MB_4m_MLLW_1of11.bag](https://data.ngdc.noaa.gov/platforms/ocean/nos/coast/D00001-D02000/D00158/BAG/D00158_MB_4m_MLLW_1of11.bag) | 1,214,889 | 固定 4 米网格，水平参考 NAD83 UTM 18N |
| [D00158_MB_VR_MLLW_7of11.bag](https://data.ngdc.noaa.gov/platforms/ocean/nos/coast/D00001-D02000/D00158/BAG/D00158_MB_VR_MLLW_7of11.bag) | 448,176 | 可变分辨率，WGS84 UTM 17N，39 个有效 supergrid |
| derived-one-gap.bag | 见 SHA256SUMS | 测试派生，复制上述 VR 件，再仅将细层中一个有效节点的不确定度置为实际填充值。派生件未由调查机构签发。 |

SHA256SUMS 可用项目根目录下的 `sha256sum -c samples/SHA256SUMS` 核验。变体生成器和独立验收都会检查原始数值。原始文件保留所有元数据；派生件的跟踪表、极值缓存及签名没有重签发，使用时须按测试件标识。
