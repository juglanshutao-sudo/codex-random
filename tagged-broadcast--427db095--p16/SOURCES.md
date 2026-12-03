# 参照与取舍

研究于本批 V1 实施前（2026-12-02 UTC）通过网页与 PDF 正文检索完成。仅记录方法归纳，源代码、教材算例和图片均未复制，资料权利属于各作者或出版方。这里的源码、输入汇编和轨迹为本项目编写及生成，无第三方运行依赖。

| 参照与实际查阅位置 | 原资料展示的能力 | 本实验的取舍及差距 |
|---|---|---|
| [Tomasulo, An Efficient Algorithm for Exploiting Multiple Arithmetic Units](https://www.cs.virginia.edu/~evans/greatworks/tomasulo.pdf)，PDF 第 6–7 页，图 4 前后的两次 AD 解码与 CDB 说明 | 读者在后一个目的标签覆盖旧映射前获取旧标签。广播可同时传到各站和相符的目的寄存器。 | 将同目的两次写化成可复验的整数乘、加例子，用动态指令号代替历史机的硬件来源编号。省略浮点缓冲和提前请求总线。 |
| [Edinburgh HASE，The IBM System/360 Model 91](https://www.icsa.inf.ed.ac.uk/research/groups/hase/models/tomasulo/tomasulo.html)，Timing、The Common Data Bus、The Arithmetic Units 正文 | 明确划分时钟阶段，描述乘法、加法、译码的优先级与保留站转发；加法器可流水。 | 对外公布统一拍边界和按年龄仲裁。两台单元都用非流水模型，结果可留在保留站等待，不能由此推算历史机周期。未运行 HASE。 |
| [Michigan EECS 470 W24 Lecture 4](https://www.eecs.umich.edu/courses/eecs470/Lec/470L04W24.pdf#page=23)，索引缓存的 PDF 正文，第 9–10 张调度讲义与第 23 张保留站段落 | 将重命名与记分牌区分，讨论就绪指令的选择策略及暂时抽离访存相关的教学简化。 | 明示单元选择策略，顺序解释器独立检验寄存器语义。本片段没有访存次序、推测执行或精确异常。原 PDF 直连在阅读工具报错，使用同一 PDF 的页锚点缓存取得正文。 |
