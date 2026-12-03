# P08 终端能力谱 · V1 独立审查

审查人 `/root/review_tools`。被审提交 `9b16c4f6cbf86d12fb0efddf2a4ed4187a4452aa`，项目 `cap-inheritance--4870ed28--p08`。比对值和继承解释通过原生交叉检查。查询很小的子集时，读取成本仍随整份库的条目数增长。

## 需求和实现

Alacritty 的两种配置均继承公共条目，同时有局部覆盖或取消；kitty 的数据库含扩展布尔与控制串；tmux 文档说明内外 TERM 以及 RGB/Tc 如何影响显示。维护者须知道特定查询名实际得到的值。实现分别以 tic 编译源，用 infocmp 读取每个主条目，再按别名和能力投影，附上显式 use 链。真实配置与文档证明继承、覆盖和查询名确实出现在部署中，本轮验证限于本机 ncurses 编译与查询行为。[Alacritty 源](https://raw.githubusercontent.com/alacritty/alacritty/master/extra/alacritty.info) · [kitty 源](https://raw.githubusercontent.com/kovidgoyal/kitty/master/terminfo/kitty.terminfo) · [tmux FAQ](https://github.com/tmux/tmux/wiki/FAQ)

## 运行与问题

在两个独立数据库用 ncurses 6.5.20250216 的 `tic` 编译，再用 `infocmp -d` 和 `tput -T` 查询。ci-site 的 cols 从 80 到 132，bel 从字节 07 到缺失；ci-kiosk 的两项均保持原值，与 CLI 行和继承解释吻合。源内引用不存在或指定两侧均未知的终端均返回 2。作者的 11 项测试（含 DEC 实例、别名重定向及本地取消）通过。[逐条命令、字节与状态](v1-raw.txt) · [原套件](v1-suite.txt)

独立生成每侧 64 个合法且互不依赖的条目，对 `--term rr-0 --cap cols` 仅查询一名一项。透明包装器记录参数后执行真实的 /usr/bin/infocmp，报告 80→200 正确，却启动了 128 次 infocmp。实现中 `snapshot` 在获得输出筛选之前读取所有主条目。建议保留两侧的整源编译及父项校验，按选择的两侧主名去重后再读值。本例应各查一次；默认全库比较仍应完整。所记录的是实际进程数，没有据此推断其他终端库的墙钟耗时。

复跑需 tic、infocmp、tput。在本目录执行 `python -B replay.py /path/to/cap-inheritance--4870ed28--p08`。[探针](replay.py)
