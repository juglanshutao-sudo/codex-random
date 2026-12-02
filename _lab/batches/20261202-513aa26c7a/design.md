# 本批次 UI 与展示参考

只读查阅 juglanshutao-sudo/codex-designer 的 feat/codex-wish-native 分支。2026-12-02 通过 GitHub API 核对分支提交为 8485e3bc873d5c6395afc0cfbcbae52560ca8ce3。以下链接固定在此提交。

## 从需求到首屏

把主流程写成一个可验证的因果句：用户做什么、系统改变什么、用户从哪里读出结果。新界面可以先画四个组织方式不同的缩略草图，比较读数顺序、第一步操作和真实内容能占多少空间。主题或视觉已指定时，沿用约束，直接解决布局与操作问题。把真正的工作对象和第一次操作放进首屏，同时确定中文字体回退、焦点、颜色分工与适用状态。[设计方法](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/design-methodology.md) · [原生流程](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/SKILL.md)

对照组织方法选择展示方式。若读者要在多项成果间查找，可采用纸墨目录的标题、细分隔线和简短实词标签，每条用实际产物截面或预览辨识。若任务要求辨认坐标、时间变化或参数的作用，优先画布、时间轴或刻度，并把操作放到对象附近。把最大面积与最强对比留给处理对象或最终结果。先检查所用字体覆盖真实语言，再用长标题和窄屏检查截断。以上为本批次的设计推论，最终布局取决于实际作品。[视觉语言与运行检查](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/craft-patterns.md) · [纸张目录示例](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/examples/05-tactile-paper-directory-and-cards.md)

## 作品展示和验收

1. 从正常入口执行一次真实操作，记录输入、输出与状态回读。涉及算法时测一个已知结果，涉及持久化时重开回读，涉及导出时打开实际文件。展示截图选用户操作后的代表状态，让读者从图片看出作品做了什么。
2. 在桌面和适用的小屏尺寸运行，等待动画稳定后保存截图。检查中文字形、水平溢出、动态背景上的标签、控件焦点、图层遮挡和子目录素材加载。动画承担信息时，检查减少动态效果状态仍能读出结果。截图记录视口、操作和状态，功能结果另附执行证据。
3. 有独立评审条件时，给评审者实际图片与用户目标，由其指出可见问题。实现者再到运行页复核，按“位置—可见证据—影响—改动—复验”处理，优先修不能读、点或恢复的操作。视觉精修至多两轮。资料、脚本或构建结果单独不能证明浏览器中的呈现。
4. 展示页或交付说明包含可运行入口、实际产出、真实截图、复现方式与尚未覆盖项。如用户授权仓库保存，写回后读取远端分支和关键文件确认，展示链接固定到已验证版本。

[完整 Wish 提示词](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/prompts/wish-mode-full.zh-CN.md) · [验收与保存格式](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/delivery.md)

此项工作查阅原生版文档和一个示例，未安装或运行其辅助 CLI。项目自身需要完成的实际操作与截图验收由相应执行记录说明。
