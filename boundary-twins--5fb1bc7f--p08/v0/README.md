# V0 · 冻结的最小实验

目标是区分 gbXML 两种几何表达。若把空间 ClosedShell 当作热分析面，壁厚与净高有可能使一个正确的虚拟分隔面看起来少覆盖。先用公开的 ASHRAE RP-1810 案例 02（room 版）验证：两空间的 SpaceBoundary 对 aim0194 应各覆盖 100 ft²，净空壳面的交集应各小于 100 ft²。反例是把另一个只接边的矩形也判为重合。先限定为轴对齐矩形，用坐标区间的乘积作为独立基线；V1 须处理任意朝向的简单多边形，并与此数值对照。

命令 `python3 v0/rect_probe.py examples/rp1810-02.geometry.gbxml`。输入可替换为原版 XML。留存 evidence/v0.txt。
