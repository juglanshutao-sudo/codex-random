# 归档比对的使用依据

资料查阅于 2026-12-01 UTC。面向重复构建的发布维护者，以及需要核对追加式 tar 历史的档案管理员。候选的验收标准是同名旧版本的内容变化可以被发现，构建时间的单独变化可以保留证据而通过指定策略，链接目标与普通文件体能被分别检视。

| 参照与实际查阅范围 | 直接观察 | 本项目据此作出的选择 |
| --- | --- | --- |
| [GNU tar 1.35 手册 §4.2.2.2](https://www.gnu.org/software/tar/manual/tar.pdf#page=75)，阅读追加、重名和 occurrence 小节 | 同一名字可被多次追加。解包到同一目录通常只留下最后一版。GNU tar 可以按次序号读取历史版本。 | 以存储名称和该名称的出现次数定位每个成员，和 GNU tar 的逐次读取结果交叉验证。 |
| [Reproducible Builds 的 Archive metadata 工作流](https://reproducible-builds.org/docs/archives/)，阅读 tar 的时间、顺序、所有权、PAX 和权限条目 | 构建环境能改变这些值。文档逐项演示怎样控制它们。 | 将可执行权限等元数据和字节、链接变化分别归类，让具体工作流选择退出码。 |
| [diffoscope 产品说明与比较输出示例索引](https://diffoscope.org/)，查阅首页的功能和示例，未在本机运行 diffoscope | 它可递归比较多种产物并输出供人阅读的报告。 | 聚焦单层成员、同名历史、精确证据和可供流水线读取的退出码。需要理解二进制内部差异时可再使用 diffoscope。 |
| [Python tarfile API](https://docs.python.org/3/library/tarfile.html#tarfile.TarFile.getmember)，阅读 getmember、getmembers、extractfile 小节 | 按名称查找默认返回最后一项。按 TarInfo 可读取指定成员。 | 顺序迭代并将具体 TarInfo 交给读取器，只读取普通文件的字节流。 |

前两项是已有工作流与具体困难的直接证据。若把两个归档解包再比较，重复名字会抹掉先前版本。若只比归档散列，修改构建时间就可能引起误判。一次无需解包的报告能减少人工逐次读取的工作量，这一改善属于工程推断，尚无用户访谈或节省工时的现场测量。

## V0 可行性探查

运行 `python3 evidence/probe.py`。在内存中构造真实 gzip tar，其中同一路径有两个版本。逐项取得的字节必须分别等于写入的数据，任一缺失即失败。原始摘要在 [v0.txt](evidence/v0.txt)。
