# 已查阅的参照

- 微软的托管堆说明描述存活对象复制、引用修正及大对象复制开销。模型以稳定句柄和逐字节验证模拟前两项，并给每次搬运计入整个对象大小。实际运行时还包含分代和回收暂停。[.NET 垃圾回收基础](https://learn.microsoft.com/en-us/dotnet/standard/garbage-collection/fundamentals)
- Oracle JNI 规范的 GetPrimitiveArrayCritical 章节说明临界区会限制回收器，运行时可以暂时禁用回收，也可能返回副本。固定对象在此实验中始终占用同一地址区间。规范解释了保持本地地址有效这个问题的来源，不能据此推断任何实际 JVM 都逐对象固定或支持本实验中的搬移。[JNI Functions](https://docs.oracle.com/javase/8/docs/technotes/guides/jni/spec/functions.html#GetPrimitiveArrayCritical)
- SQLite VACUUM 文档给出了重建文件、重排存活数据和减少碎片的外存对照。它帮助区分空闲总量、空洞的位置以及完整重建成本。本项目维持固定容量，并逐次记录有预算的局部复制；数据库完整重写的事务和磁盘语义超出范围。[SQLite VACUUM](https://www.sqlite.org/lang_vacuum.html)

均查看上述原始文档的相关章节，项目未纳入外部源码、摘录或数据。实现、原始布局和实验输出为本项目原创。
