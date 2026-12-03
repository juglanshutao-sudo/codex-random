# buildingSMART“User assignment”的两个历史版本

两份 ZIP 均由 buildingSMART International Ltd. 公开发布，仓内以不同文件名保存，ZIP 字节逐字保留。原件采用 Creative Commons Attribution-NoDerivatives 4.0 International 授权。[原仓授权](https://github.com/buildingSMART/BCF-XML/blob/f18516f596bf3dbfe83c8178166c1a3b7b60fe9f/LICENSE) · [CC BY-ND 4.0](https://creativecommons.org/licenses/by-nd/4.0/)

| 本地文件 | 提交日期（UTC） | 原文件 Git blob | 来源 |
| --- | --- | --- | --- |
| `assignment-before.bcf` | 2021-03-08 | `b7475a4aced0d9ea263ce32bbb6b49eb2f68e399` | [原包 #315](https://github.com/buildingSMART/BCF-XML/blob/77a9fe6f54c66935127a7fbec0eb20366838b91f/Test%20Cases/v3.0/Markup/User%20assignment/User%20assignment.bcf) |
| `assignment-after.bcf` | 2021-03-16 | `f9a6b33d53f73fffeb29a8d73756a63e29db471d` | [原包 #329](https://github.com/buildingSMART/BCF-XML/blob/f18516f596bf3dbfe83c8178166c1a3b7b60fe9f/Test%20Cases/v3.0/Markup/User%20assignment/User%20assignment.bcf) |

两包均声明 BCF 3.0，各有一个 Topic，GUID 为 `7ad1a717-bf20-4c12-b511-cbd90370ddba`，负责人均为 `Architect@example.com`。评论 GUID 和被引 ViewPoint GUID 在两个版本中也分别相同。

| 同名文件 | 旧轮解压字节数 | 新轮解压字节数 | 原包观察 |
| --- | ---: | ---: | --- |
| `Viewpoint_f6a0cc29-056c-4d4f-95fa-41aa9cc14416.bcfv` | 1,591 | 1,551 | 将 CRLF 换为 LF 后 XML 字节相同。 |
| `Snapshot_f6a0cc29-056c-4d4f-95fa-41aa9cc14416.png` | 22,368 | 65,185 | 同名截图内容变化。 |

实跑两个原始 ZIP 得到同一议题、2 项文件变化、0 项待核查引用，C1、C2 都能按两轮包内路径重新读取附件并核对 SHA-256。该材料来自官方格式测试套件。现场会议、跨厂商独立导出和协调员实地操作尚缺一手验证。改派、内部目录改名、议题范围增减与评论疑似撤回/新增另外用合成包演练。
