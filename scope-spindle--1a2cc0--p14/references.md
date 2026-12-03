# 参照和价值依据

2026-12-03 查阅以下三个一手资料。课程中的捕获案例和标准规定是公开依据。本批推断是有人会愿意把最小复现保存成文本，在命令行按源码位置追踪绑定；本批未开展用户访谈或市场用量调查。

|参照与阅读位置|作品借鉴|具体检验|差距|
|---|---|---|---|
|R7RS small §4.3 的 hygiene 与 referential transparency 两条规则|模板的私有绑定、定义处自由名与来自调用方的语法要分别处理|capture 在同名时得 19，definition 在 fee 被遮蔽时得 15。逐名查到不同绑定位置。|固定元数和单模板，未实现 syntax-rules 的字面量匹配和省略号，也不声称可执行 Scheme。|
|Racket Guide §16.1.1–2 的 swap 展开和 tmp、set! 遮蔽|让同一个例子跑过卫生和朴素两条路径；用临时捕获造成可观察数值差异|原创 invoice 同时产生错误实参与错误费率，输出 22 和 54；两个错误可以分别在报告中定位。|核心仅含整数、绑定及算术。不能运行 Racket 的赋值 swap 或宏步进器。|
|Matthew Flatt, Binding as Sets of Scopes，POPL 2016 与作者的 §2 Scope Sets for Pattern-Based Macros|同一拼写与源码位置不能唯一标识一次展开；区分绑定、引用、调用的动态实例|nested 同一模板源位置获得两个私有身份，模板里的 post 解析回其定义处宏。|该文以 scope 集合的包含关系定义解析，并能表示复杂作用域。此实现限于嵌套词法环境、显式参数上下文与局部新身份。|

[R7RS small §4.3](https://standards.scheme.org/corrected-r7rs/r7rs-Z-H-6.html#node_sec_4.3) · [Racket Guide §16.1](https://docs.racket-lang.org/guide/pattern-macros.html) · [Flatt 作者稿](https://www-old.cs.utah.edu/plt/publications/popl16-f.pdf) · [作者对 pattern-based macros 的讲解](https://users.cs.utah.edu/plt/scope-sets/pattern-macros.html)

程序、收费案例、嵌套案例及手写核心均为本批原创。上列文档仅作引用。
