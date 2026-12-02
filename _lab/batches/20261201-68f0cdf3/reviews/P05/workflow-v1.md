# P05 使用流程与边界复核

评审任务 `/root`，未参与该项目实现。受审提交 `034e565eee8ce51215b92d0175b57caa85c73d36`。独立从 Git 归档快照运行原始程序，临时目录承载输入和输出。Python 3.12.14，Linux。

对原版 NotoSansThai-Regular.ttf 复制出两个不同路径，运行 `python3 rollcall.py --json one.ttf two.ttf`。退出 1，发现为 ps.collision、slot.overlap，未区分同字节重复打包和异内容同名。接着用 fontTools 生成两个字面，Windows 英文 ID1 分别为 Family0/Family1、ID6 为 Face0/Face1、简中 ID1 均为 LocalShared；两个都是 Regular。结果退出 0、findings 为空。实际登记承诺区分重复内容，并向用户定位兼容家族的样式槽。请按内容区别重复文件，按可比较的本地化 ID1 核对槽位，避免将不同语种名称任意配对；复验包括同一字体多处路径、不同内容同名、英文不相同但同一中文记录的冲突。

状态为待负责人改进及复验。
