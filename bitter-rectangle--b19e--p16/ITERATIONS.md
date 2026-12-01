# Bitter Rectangle 迭代

| 阶段 | 风险与实际改动 | 验证证据 |
|---|---|---|
| V0 核心验证 | 采用转置规范键，把胜负、剩余步数的缓存与当前朝向的动作恢复分开。独立位图穷举避免二维坐标和缓存转置导致错误提示。 | [125 个小盘对拍、六关和最大盘](evidence/v0-engine.txt) |
| V1 完整实现 | 增加六个获胜开局、自由尺寸、完整人机对弈、可导出证明、游戏回放、断点存档、键盘和触屏。 | [浏览器实机验证](evidence/v1-browser.txt) · [桌面](evidence/desktop-v1.png) · [手机](evidence/mobile-v1.png) |
