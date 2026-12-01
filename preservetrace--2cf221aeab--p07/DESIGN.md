# P07 · Preservetrace / 馆藏数字对象的保存履历
登记序号 1048；立项时约定；负责人 /root/p07；CLI；2026-12-01 UTC。

馆员接收馆藏移交元数据，需回答某个格式迁移事件关联的源对象、结果对象、执行工具究竟是哪一条记录，以及哪些引用没有随包移交。Archivematica 实际将各保存事件和执行者存放在分散的 METS 节点；一个事件可涉及多个代理，原始文件和规范化文件有不同事件，标识类型决定标识值的含义。这是真实操作依据；跨包追踪可缩短人工检查耗时尚是推断。
 
操作：传入一个或多个 PREMIS v3 XML（或包含这些实体的 METS），按实体类型、identifierType 和 identifierValue 建立跨文件索引。解析事件的 linkingObjectIdentifier 及 linkingAgentIdentifier、对象的 linkingEventIdentifier。显式区分被引用及引用方、source/outcome 角色及不明角色；未解析或重名时给出候选和出处，绝不任意猜选。追溯特定对象→保存事件→相关代理及源对象，以 JSON / CSV 供离线重查。相同数值不同标识域应分离；对自环、重复边和反向声明终止；保留可定位的输入文件和节点顺序。仅证明文档内的关系，不能据此证明保存操作确实成功、包内位元未损坏；未声明的 METS fileSec 继承关系不擅自推断。

实读参照：
- [Library of Congress PREMIS 标准维护页](https://www.loc.gov/standards/premis/)：规范及其 3.0 数据字典、示例/词表入口，独立实体构成互操作性基础。范围限于身份关系子集。
- [Archivematica 1.17.1](https://www.archivematica.org/en/docs/archivematica-1.17/user-manual/metadata/premis/)：METS digiprovMD 的 format identification 实例含三个不同标识域代理，另有 normalization 示例。用于需求和示例验收。
- [METS Reader & Writer](https://github.com/artefactual-labs/mets-reader-writer)，README blob 2209a21bef1a0f0f292303125c7fb8c647fbb736：fromfile/fromtree 等 API；对照成熟 METS 读取器的 XML 容器支持。原创新实现采用 Python 标准库，源码不移植。

差异：seq19 Index00 认领 CD 预间隙归属；旧 Dayroll 多机录音时间摆放已有平行认领；同批 P06 使用剪辑时码。BagIt 扫描字节清单，EAD 计算实体容器继承。本题以事件为中介勾连保存履历与角色证据。本题需要处理跨 XML 名空间包装、标识符别名与多义性、路径方向及悬空链接。主不确定性为提交方使用的角色词表，必须保留原值并开放未知状态。验收覆盖跨文件拼接、一个事件多个代理、反向声明、异域同值、歧义/悬空、输出重开和结构错误；用原样或可追溯独立样例实测解析。
