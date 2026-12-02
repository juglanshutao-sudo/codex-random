# 备选 · 布卷验收图 · roll-inspect

纺织品质检查员逐卷定位疵点，丈量长度和可用门幅，按买卖双方约定的规则签出每卷的接收、拒收或需要重检的理由。在脱机工作站以卷号、装运批号、实际已检长度、实测门幅和疵点坐标为输入，得到可打印的疵点分布图、各规则累计罚分、每百平方码标准化得分和按实检面积加权的批次摘要。V-Trust 明说先按疵点严重程度评分，再按公司约定判定。改善假设是把质检员录入位置到采购人员重查分数写在同一张单上，现场可用性未实测。[V-Trust 的分级说明](https://www.v-trust.com/en/our-services/inspection-standards/other-reference-standards)

参照 V-Trust 的尺寸分类及完整样例、生产厂 Fersan 按卷处理的图解，以及 TS Global Inspection 的四分制计算工具。借鉴可追查分数、真实幅宽/实检长度及合同阈值三个要点，均据公开文档。难点一是同码内多处疵点、连续疵点和破洞按指定买家规则处理；难点二是英制/公制换算、分段宽度和批次面积加权避免算术平均偏差。最大的未知是客户合同规则差异；筛分标准存放在可导出的规则页，由经办者明确选择。所需资源为离线表、规则和可打印的本地环境。验收用 V-Trust 例 120 码、45 英寸、22 分，计算精确基准 44/3 ≈ 14.6667 分/百平方码；再加入第二卷验证按面积加权总分。加入恰处尺寸和长度边界的疵点，输出其对应规则及坐标。与本库织物绘样和针数推演的机制不同；在 673 条共享 JSON 中搜索“验布、织疵、布匹、布疵、fabric inspection”等无匹配。实际买家验货单和合同仍需授权取得，演示使用虚构坐标。[Fersan](https://www.fersantekstil.com/en/knowledge/four-point-inspection-system.html) · [TS Global Inspection](https://tsglobalinspection.com/en/services/fabric-inspection/)
