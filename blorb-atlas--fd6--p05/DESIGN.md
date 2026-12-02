## P05 · Blorb 资源查找预检 / blorb-atlas

**用户行为和需求。** 交互小说作者或归档员提交 .zblorb 时，希望知道游戏对图像、声音和故事程序的资源调用最终打开的是哪段字节。Blorb 规范有按图号 3 查找实际资源的实例。作者维护的 blorbtool 可同时列出物理块、字节位置和资源，Glk 的加载接口也区分资源号与块序号。我们推断把损坏引用指向了哪个块头、块内或填充字节展示出来，有助于打包人员定位错误；尚无节省耗时的实测。[Blorb 规范](https://eblong.com/zarf/blorb/Blorb-Spec.html) · [维护者的 blorbtool 源码](https://eblong.com/zarf/blorb/blorbtool.py) · [Glk 规范](https://github.com/iftechfoundation/ifarchive-if-specs/blob/main/Glk-Spec.md)

**机制、交付与技术条件。** 离线命令读取 FORM/IFRS，通过大端长度和奇数填充独立建立物理块起点表，再将唯一首块 RIdx 的每个 (usage, number) 对应到从文件开始计算的确切块头。不执行故事程序。输出可查询的逻辑资源目录、物理块范围、索引行出处、封面 Fspc → Pict 的二跳查找及错误偏移；维护者可复现单一游戏资源调用。可用 Python struct 与原创二进制样书，无需解释器或第三方素材。

**三个参照与差距。** ① 已查阅 Blorb 2.0.5 §1–3、封面说明，RIdx 的记录是 12 字节，多个资源可以合法指向同一块，封面引用的是图片资源号。② 已查看 blorbtool 的源码头部和块列表输出说明，它能列出真实字节位置；本项目集中在因果链和按逻辑键查询，拟交付清单不编辑故事包。③ 已查阅 Glk 的 giblorb_load_resource 与块序号说明，加载器依据 usage/resnum 定位，资源序号和块位置应各自单独可核对。[规范](https://eblong.com/zarf/blorb/Blorb-Spec.html) · [blorbtool](https://eblong.com/zarf/blorb/blorbtool.py) · [Glk](https://github.com/iftechfoundation/ifarchive-if-specs/blob/main/Glk-Spec.md)

**相近登记。** shapeledger--13021313--p08 交叉比较 SHP 与 SHX 几何记录偏移和 DBF 行。runfold--33f78d6c--p05 和 bwf-slice--33bd978d--p15 处理 RIFF 声音的标记和时间。Blorb 的特色是模拟运行时的资源键查找、合法别名及封面到图片号的二级引用，与上述物理记录一致性及时间轴编辑的核心产出有区别。

**主要难点及不确定性。** 1. 区分块首、块载荷、奇数填充及文件外，兼容共享同一物理起点的不同资源号。2. 逻辑键的冲突、元数据块和复合 FORM/AIFF 的资源语义必须区别；未索引的合法元数据块不会触发丢失资源误报。未知在将新用途、新类型与已经确认的类型不匹配区分；报告保留无法判定状态。

**V0 与验收。** 手工计算一个带奇数长度 ANNO、ZCOD、合法 Rect、两个 Pict 编号共享 Rect 的小包和有效 Fspc。目标是输入游戏所见的资源号，输出与手算一致的绝对字节起点与类型。交付时分别注入索引落入载荷、落入填充、重复同一逻辑键、丢失封面目标、越界声明长度；干净包的合法别名与元数据无误报，损坏包显示原因及位置，并保留原文件。覆盖目录和单键命令、JSON 及失效返回码。
