# 设计与迭代

参照 Codex Designer Wish 的 [设计方法](https://github.com/juglanshutao-sudo/codex-designer/blob/feat/codex-wish-native/references/design-methodology.md) 和 [工具参考](https://github.com/juglanshutao-sudo/codex-designer/blob/feat/codex-wish-native/references/wish-toolkit.md)，并读取同分支 SKILL.md。

| 视觉方向 | 表达方式与取舍 |
| --- | --- |
| 印刷校样台 | 米色纸张承载并列图版，虚线与斜纹直接标注视口和空白。能用同一张图比较三种几何后果。 |
| 暗色示波器 | 网格、台阶色和参数仪表突出坐标测量。高密度叠加遮盖导入图形的原有颜色。 |
| 叠片描图 | 各画幅在同一个中心叠透明轮廓，便于读尺寸和中心偏移。不同视口的具体裁切可能相互干扰。 |
| 编辑器检查窗 | 左侧是源码树和属性，右侧是当前选中的视口。专注大图和源码定位，牺牲跨画幅的直接比较。 |

选择印刷校样台。采用 Noto Serif CJK 系列标题、系统无衬线设置、等宽数据。深绿用于可操作的边框和表头，陶土红用于错误和焦点。桌面左侧编辑、右侧校样；移动端为纵向流程，提供到结果的跳转。无过渡动效，校样直接切换。样图使用原创基础几何，生成视觉内容可完整离线复验。

## V0 规则试验

事先写了 3 项规则测试，覆盖非零 viewBox 原点、xMax 对齐、meet、slice 和 none，以及非法输入。初次运行因实现模块缺失而失败；加入规则模块后全部通过。图像仍靠独立浏览器检验。见 [红](evidence/v0-red.txt) 和 [绿](evidence/v0-green.txt)。

## V1 端到端校样

加入 SVG 重建、视口组合、按画幅渲染、浏览器独立矩阵测量以及 JSON 导出。Chromium 运行校样主流程，包含含脚本与外链属性的文件导入检查。修改源码或尺寸立即冻结先前报告的导出，直到重新生成。实际打开并检查了桌面和移动两张截图，小屏表格可以横向滚动，不导致整页横向溢出。

待独立评审后，用 V2 关闭实际问题，V3 评估增加对齐方式、可观察差异或更深层的视口诊断。
