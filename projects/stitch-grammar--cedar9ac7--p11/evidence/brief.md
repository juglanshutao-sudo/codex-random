# 工作约定与验收目标

用户是改写花样的手织者。首尾留边、中间重复、正反面换向，使文字指令中一个加针或减针错误常到下一行才显露。Brooklyn Tweed 教程的袖边实例要求按针数预留下一个边针，Tin Can Knits 的多尺码教程同时出现定长和按剩余针数重复。这是公开工作流程依据。减少试织前的人工数针是本项目推断，尚无实际织者可用性调查。[Brooklyn Tweed](https://brooklyntweed.com/pages/reading-charts) · [Tin Can Knits](https://blog.tincanknits.com/2020/10/08/reading-multi-size-knitting-pattern-instructions/)

|实读的一手参照（2026-12-02）|提取的约束|检查|
|---|---|---|
|[Craft Yarn Council 缩写表](https://www.craftyarncouncil.com/?q=node/32)，针法与重复记号表|KFB 同一旧针织两次，K2tog 和 SSK 均二并一但倾斜方向不同|两输出共享父节点，两合并保留两父节点和指令名|
|[Brooklyn Tweed 的 Reading Charts](https://brooklyntweed.com/pages/reading-charts)，整形图、读图方向和符号图例|平织从下向上，第一行正面从右边开工，反面从左边开工；同一正面纹理在反面要换织法|翻行后回查不对称谱；直接把图中文字当动作，从指示边开始，KFB 横跨两个新针格|
|[Tin Can Knits 多尺码指令](https://blog.tincanknits.com/2020/10/08/reading-multi-size-knitting-pattern-instructions/)，嵌套分组和留边重复章节|重复既可能有固定次数，也可能尽量织到边针|V1 对照嵌套固定次数；V3 为留边织法提供能校验的随宽度重复|

这些资料为在线教程或术语，未安装第三方产品。教材原文、图片和样谱均不随项目分发。公开资料只用来核对机制，编译器、图例和示范花样为本项目编写。

实现选择是离线 Python CLI，用固定的织物正面从左到右列号标记每行每个活针。文字输入一直是工作顺序，两序列只在行边界换向。模型的父节点表示从哪些现有活针织出新圈，YO 是新起源。物理纱线走向与布面变形不在模型内。

预先验收：分别使行长增、减、维持；嵌套重复满足针数恒等式；跨两次翻行追查刚起的 YO 和共享祖先；过度取针、漏织、预计针数错能定位源行/列；重开 SVG 对照底部行号、箭头、KFB 跨格。样例必须实际编译，附真实输出。核心不确定性是合并后再分裂的共享祖先会否在换向时被丢失。V0 用有名字的旧针手算并运行小模型。
