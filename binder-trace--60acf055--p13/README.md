# Binder Trace · 自由变量去了哪里？

给正在手算 λ 演算的学生和助教。把作业里的开项输入终端，先猜一个 β 步，再看选中的子树、约简前后的绑定关系和仍然自由的名字。可以保存整段推导，在下一次讨论时直接回到有分歧的一步。

## 第一题

在本目录用 Python 3.10+ 运行（实测 CPython 3.12.14）。只用标准库。

~~~sh
python -B binder.py trace --file examples/capture.lambda --steps 1 --indices
python -B binder.py alpha 'λz.y' 'λy.y'
~~~

第一条从原题 (λx.λy.x) y 开始。输出中的 v0、v1 是回读时分配的绑定名。第 0 帧的 #1 穿过内层抽象找到 x。第 1 帧是 λv0.y，索引行给出 λ.'y，自由变量集仍然是 {y}。第二条将它与 λy.y 比较，得到 alpha_different；后者的 y 指向自己的绑定器。两个只差绑定名的项则给出 alpha_equivalent。

## 做一遍策略对照

~~~sh
python -B binder.py trace --file examples/discard.lambda --strategy outer --steps 2
python -B binder.py trace --file examples/discard.lambda --strategy inner --steps 2
~~~

outer 每次挑最左最外红式，一步得到 answer。inner 每次挑最左最内红式，在右参数 Ω 上走两步后仍有下一步。两个策略都检查抽象体。normal_form 表示全树已无红式，step_limit 表示还有可选红式且步数已用尽，term_limit 表示下一次完整替换会超出项规模上限。后两种状态均保留最后完整帧和待约简位置；单凭预算用尽无法判定发散。

路径从 root 开始，L、R 分别进入应用的函数、实参，B 进入抽象体。每帧的 ⟦ ⟧ 标出该帧中所选的整个应用。β 表示这一步已执行，pending 表示停在该红式前。--indices 中 #0 对应最近绑定器，#1 向外再走一个；'y 中的前缀表示自由名。FV 可以在丢弃参数后缩小。

## 观察一次移位

~~~sh
python -B binder.py replay evidence/cross-scope.json --step 0 --indices --explain
~~~

这一步把 λz.b z v0 传给 λx.λw.x (w a)。先沿 replace 行右侧的路径，在下一帧找到插进去的实参。它跨过 w，索引行从 λ.#1 #0 'v0 变成 λ.#2 #0 'v0：b 要多跨一层，z 仍由自己的 λ 绑定，自由名字 v0 仍可辨认。reindex 行从另一路径展示 a 的 #3 减为 #2，因为被约简的 λx 已经消失。每条箭头左边的地址属于当前帧，右边属于下一帧。global free 只列在整道题中自由的名字。重新运行下式，可看到完整前后两帧。[实录](evidence/v3-lesson.txt)

~~~sh
python -B binder.py trace --file examples/cross-scope.lambda --steps 1 --indices --explain
~~~

当同一绑定器有多次引用时，replace 为每次引用单列一行。如果参数被丢弃，会显示 discard。到达预算或规模边界时只提示尚待执行的红式。

## 保存、复核与修改题目

~~~sh
python -B binder.py trace --file examples/shadow.lambda --json > shadow-trace.json
python -B binder.py replay shadow-trace.json --step 1 --indices
python -B binder.py replay evidence/capture.json
python -B binder.py trace '(\x.x) ((\a.a) z)' --strategy inner --steps 1
~~~

replay 从保存的源项、策略和步数重新计算，并逐字段核对帧、红式位置、自由变量和终态。--step 0 是输入；省略 --step 会列出所有帧。读取指定帧会显示该帧的动作、已经走过的步数和单独标出的全程终态。回放会拒绝任意层级的重复字段。格式 binder-trace/1 可重开 V1 的存档。普通 trace 和 replay 只读取输入。保存时为 shell 重定向选择新的文件名。alpha 比较结果相同返回 0、不同返回 1。语法、步数、输入文件或回放错误返回 2；trace 的三种规约终态都返回 0，便于记录部分推导。

[练习目录](examples) 中每个 UTF-8 文件是一道可修改的题。shadow 把实参穿过两层同名绑定器，fresh 把 v0、v1 同时用作自由名，siblings 提供两个互不包含的红式，church-two 从后继函数规约得到 Church 数字 2。omega 和 discard 可以配对练习预算的含义。[真实终端记录](evidence/session.txt)

## 语法与运行边界

~~~text
term   ::= ('λ' | '\') name+ '.' term | atom atom*
atom   ::= name | '(' term ')'
name   ::= [A-Za-z_][A-Za-z_0-9']*
~~~

相邻名称须以空白分隔，应用左结合，抽象体向右延伸。将用作函数或实参的抽象括起来。自由名逐字区分，包括大小写和末尾撇号。命名回读可以重新输入，⟦ ⟧ 高亮与索引行仅用于看结构。绑定名按深度确定，并跳过当前项的全部自由名，所以 α 改名得到相同的命名回读。不同帧中同一个 v0 只表示该帧的绑定位置。

最多 100 个 β 步，每个完整项最多 2,048 个树节点、100 层，源文最多 256,000 个字符，名称最多 64 个字符，语法嵌套最多 220 层。缩写的多个绑定器逐一计层。JSON 回放限制 96,000,000 个字符。此交互以对照课堂规模的项为目标；没有 η 约简、宏定义或无界归一化判定。

## 核心机制与复现

解析到局部无名树，Bound 使用从零开始的索引，Free 使用原名。删除一个抽象时同时替换命中的索引、调低指向更外层的索引；实参进入新的绑定器时只移位其外部引用。详见 [代换不变量](evidence/scope.md)。两种策略沿树扫描一次选出一个红式。构树时记录尺寸，在项复制越界时停在原帧。初版主要不确定性是多次遮蔽后能否辨认原自由变量，因而同时给出可重读名字、索引视图及每步 FV。学习者理解效果仍需课堂观察。

~~~sh
python -B stages/v0/probe.py
python -B checks/check.py
python -B checks/replay_regression.py
python -B checks/explain_check.py
python -B checks/session.py
sha256sum -c evidence/v3.sha256
~~~

对照器使用另一套命名树、独立的语法读取、带新鲜名字的代换，以及先枚举全部红式再筛选路径的方法。逐帧检查 α 关系、自由名、回读、路径、状态。枚举 x、y 字母表上 1–8 节点的全部项，再加入固定种子的较大项与练习。结果见 [V3 验证记录](evidence/v3-checks.txt) 与 [迭代记录](iterations.md)。这些有界检查不能替代任意项的机械化证明。

## 对照与来源

- Waterloo 的 DeBruijn 讲义以 0 和 1 对比访问哪个外围绑定器，并解释如何把自由引用关联到上下文。这里的自由变量直接保留名字，所以输入开项可以脱离外部上下文进行回读。V3 的逐引用替换视图将移位的前后索引与命名实参放在同一帧对照。其依类型编码比本项目的运行时边界检查更强。[Waterloo, §16](https://cs.uwaterloo.ca/~plragde/747/notes/DeBruijn.html)
- Ben Lynn 的解释器提供可运行样例、λ 前缀和按优先级的打印。我们沿用常见结合规则，把单个红式和两种策略的差异写入可重放的课堂记录；练习保存在文本文件。[Lambda Calculus](https://theory.stanford.edu/~blynn/lambda/)
- Stony Brook 的讲义用树图说明一个项可能有多个 β 红式，区分 normal order 和忽略抽象体的求值，并给出错误替换跨过同名绑定器的反例。这里用可定位的 B/L/R 路径表达树图上的选择，用独立命名代换复核遮蔽。[CSE 526 handout，页 5–7](https://www3.cs.stonybrook.edu/~cram/cse526/Spring20/Lectures/untyped-lambda-handout.pdf)

这些公开的课程实例提供教学使用场景。代码、命名预言机、题目和运行记录在本目录编写，未复制讲义图像或示例实现，运行无需联网。项目归属 20261201-60acf055 / P13 / G（算法与基础系统），负责人 /root/p13，目录 binder-trace--60acf055--p13。
