# 用户需求与参照

设想用户在发布前改动一个共享 terminfo 条目，手上还有通过别名访问的串口终端和一家关闭编辑功能的接收端。发布评审需要知道哪些查询名会看到不同的值，以及本地取消是否真的挡住了变更。下面是这个场景的公开依据；没有开展用户访谈。

| 实读材料 | 具体观察 | 影响本项目的决定 |
| --- | --- | --- |
| [tmux FAQ 的 TERM 与 RGB 条目](https://github.com/tmux/tmux/wiki/FAQ) | 维护者要求确认复用器内外的 TERM，并说明 RGB/Tc 可影响真彩判断。 | 以消费者实际传入的查询名为入口。两个别名共享一条主记录时，报告分别列出查询名和主条目；打开扩展能力。 |
| [Alacritty 的 alacritty.info](https://github.com/alacritty/alacritty/blob/master/extra/alacritty.info) | 两个颜色配置都继承 alacritty+common，各自覆盖 colors；direct 条目取消 initc，两个条目均取消 setb 和 setf。 | 同时呈现编译结果与源内 use、覆盖、取消声明。样本里的固定终端可以作为未受影响的负对照。 |
| [kitty 的 kitty.terminfo](https://github.com/kovidgoyal/kitty/blob/master/terminfo/kitty.terminfo) | 文件含扩展布尔项、扩展字符串、转义的逗号、参数程序和无空格的描述。 | 按 ncurses 单字段格式读取字符串，保留参数程序；单词描述触发的兼容提示可追溯。 |
| [tic](https://invisible-island.net/ncurses/man/tic.1m.html)、[infocmp](https://invisible-island.net/ncurses/man/infocmp.1m.html)、[toe](https://invisible-island.net/ncurses/man/toe.1m.html) | tic 的编译输出库与搜索路径可配置；infocmp -F -r 支持两源对照，-A/-B 可比较两个编译库；toe -u/-U 可查看依赖方向。 | 采用原生编译与跨库差异作为基线，再按查询名/受影响能力编排证据。对最小样本实跑 toe -U，ci-base 的使用方有 ci-field 和 ci-kiosk，实际上仅前者发生能力变化。 |

## 针对现有方法的差距

手工运行 infocmp 能直接核查单机，也可用 -F -r 扫描源。维护者还要把别名重定向、仅出现在一侧的名称和多个受影响名称整理成发布记录。终端能力谱把这些工作放进一次可重复调用，并保留双方源依赖。它依赖运行机器的 ncurses 解释和自包含输入；没有检测真机表现，也没有模拟 tmux 的运行时 overrides。
