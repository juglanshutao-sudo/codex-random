# 来源、需求及取舍

2026-12-01 UTC 浏览了以下原文，查看范围与采用的能力分别如下。

| 来源 | 实际观察 | Brickbill 的取舍 |
| --- | --- | --- |
| [LDCad 公开需求与作者回复](https://forums.ldraw.org/thread-23008.html) | Jeff Boen 于 2018-11-02 说明刚完成 1400 多件的模型，想找一份全部用件清单。后续用户询问缓冲交换和人仔组件，2024 年回复给出了 All Parts Used In The Current Model 菜单的文本导出路径 | 备料与表格导出有直接案例。可追到具体行号是项目推断的改进，尚无外部使用者测量。采用命令行重跑同一个清单 |
| [LDraw 文件规范](https://www.ldraw.org/article/218)与[多文件扩展](https://www.ldraw.org/article/47.html) | 阅读类型 1、16/24 颜色、直接色，以及 MPD Structure、FILE、NOFILE、!DATA 与带多个 house 实例的样例 | 将实体目录与虚拟子模型分开，文件名作为剩余整段处理，并给重复装配保留每个父引用的颜色与行号 |
| [LDView 公开导出示例](https://tcobbs.github.io/ldview/m6459.html) | 实际查看 m6459 的 74 件清单。2412b 分别按黑色与透明红色列数量，页面另列描述、图片 | 采购行的键采用零件号与颜色，增加库存缺口与引用说明。未运行 LDView，没有测图片渲染、在线查库或不同软件的相对速度 |
| [OMR 模型规范](https://library.ldraw.org/documentation/official-model-repository-omr-standards/official-model-repository-omr-specification)及[官方示例原件](https://library.ldraw.org/library/omr/6801-1.mpd) | 阅读文件命名、内嵌非官方零件和 Model 头的区分；下载 6801-1，逐行核对 3 个 FILE 定义与 28 个叶引用 | 保留完整名称并按声明种类及实体目录定界。官方模型实测与双支架重复继承实验各覆盖一种风险 |

6801-1.mpd 于 2026-12-01 从 OMR 下载，2338 字节，SHA-256 为 `17c53720d804a10b7ca3e6c34acf1b1a975a154367aeb8c4db5c3f48d130b986`。作者 Willy Tschager [Holly-Wood]，保留原始字节及 CC BY 2.0 声明。[许可证说明](../examples/CAreadme.txt) · [LDraw 旧版贡献协议中 OMR 的适用条款](https://library.ldraw.org/documentation/licenses-and-legal/ldraworg-contributor-agreement)

双支架 MPD、目录、库存表、源码及测试在本项目中独立编写。开发使用 Python 标准库、命令行、LDraw 官方资料及网页检索。未收集用户访谈，也未核实这些号码在具体商店的挂牌情况。

V3 另于 2026-12-01 从 OMR 下载 [10030-1.mpd](https://library.ldraw.org/library/omr/10030-1.mpd)。Roland Dahl 的原件含 194937 字节，SHA-256 为 `64b86baafbc4b5b1c1026017f354eaf4107fd255e07010c46f3921a05ddbdd19`。保留原始文件、作者与 CC BY 2.0 声明。示例用 163 个外部 DAT 名称构成的目录复查用量；此目录不校验实际库版本。另一种逐实例枚举的实现单独读取该 MPD，验证完整 CSV 的每一行。
