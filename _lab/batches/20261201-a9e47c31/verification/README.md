# 从干净源码复验

项目源码快照为 [085d5e873d58](https://github.com/juglanshutao-sudo/codex-random/commit/085d5e873d58986348dbec2c023b7e98fb5211f5)。每次检查从 Git 归档解包到独立的临时目录。下列已测代码与最终源码逐目录比较 Git 树对象；目录树相同即包含逐字节相同的文件和权限。

| 槽位 | 运行日志 | 已测提交 | 完整项目目录树 |
|---|---|---|---|
| P01 | [原始输出](p01.txt) | eebec1ac12eb | 2a31e884657a4d3974307516e142aba3e01053b7 |
| P02 | [原始输出](p02.txt) | eebec1ac12eb | baefea29e9eb30d15d014dd3aa6628af2aa3522c |
| P03 | [原始输出](p03.txt) | eebec1ac12eb | e75217fdd1e5cdb3859a29a56e36cdf381b95e5c |
| P04 | [原始输出](p04.txt) | eebec1ac12eb | 65a273f5309b321eecdbc3797987aa9e9ac222bb |
| P05 | [原始输出](p05.txt) | eebec1ac12eb | e879cfcebe0c8605d9a7e50186631556e0c4cc2c |
| P06 | [原始输出](p06.txt) | eebec1ac12eb | abfe841446c87c38cc17572bef3a0799157cd316 |
| P07 | [原始输出](p07.txt) | eebec1ac12eb | 7a4c0216d92a55317fa1ece1685839ef54988305 |
| P08 | [原始输出](p08.txt) | eebec1ac12eb | c3d9f5ca4ea7426d9104b8be446c1f8033f0885e |
| P09 | [原始输出](p09.txt) | eebec1ac12eb | d1c34fd632d2f521b20823cfbfe57dd3d6010822 |
| P10 | [原始输出](p10.txt) | eebec1ac12eb | f88e6dcfe46e826af12920ad2526e68e012bc1d8 |
| P11 | [原始输出](p11.txt) | eebec1ac12eb | 1600e9fa935adf65cc0ad7a292cd313327948627 |
| P12 | [原始输出](p12.txt) | eebec1ac12eb | 03424f68c68f96c83bc7feebf5eb0ec2f5572e8c |
| P13 | [原始输出](p13.txt) | eebec1ac12eb | 543aa51255f9d1bd9ff9ba5398a97f6bc4a4f1f2 |
| P14 | [原始输出](p14.txt) | eebec1ac12eb | 1d10082c2cb4ee0c9d1a0718aa223e7634082494 |
| P15 | [原始输出](p15.txt) | 085d5e873d58 | 686aacdd2497b422c806a4a38fdea847cb960d4e |
| P16 | [原始输出](p16.txt) | eebec1ac12eb | 591d7e51195444accdea5682c8603ebdf87b33cf |

测试覆盖范围以各条命令及项目独立评审为准。界面验收使用 Linux Chromium，移动尺寸通过浏览器模拟。教学仿真、机器计时与数字印版的实测边界见各项目说明。
