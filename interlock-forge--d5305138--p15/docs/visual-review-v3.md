# V3 作者实际看图记录

本记录是 owner `/root/p15` 的直接视觉检查，不能替代独立 creative review。检查的当前文件 SHA 在 `evidence/v3/visual-check.json`；只有实际打开过的图片标为 viewed。

## 第二次恢复的三张 hero

分别通过图像查看工具打开 `media/apprentice/blender-hero.png`、`media/paired-slide/blender-hero.png`、`media/changed-key/blender-hero.png`。三件入门合并、四件群组接缝、改关键件后底角归属的差别可见，实体未被画框裁切。薄接缝沿几何边界存在，色块仍可区分。它们确为第二次恢复新渲染字节，不等于旧 source-manifest 的图哈希。

原 `poster.png` 是保留的旧组合图，并未在这轮为三原作品重新嵌入新 hero；当前 manifest 如实区分这种来源。没有用“文件都恢复”暗示三幅新图与旧字节一致。

## 新 40 mm 设计的实际检查

新路线的输出在 `evidence/v3/run/custom/media/`。

| 实看文件 | 观察 |
|---|---|
| poster.png | 第一版 Workshop restart 标题超出右边界；已保留失败图。修复后真实 Blender/静态重渲染，标题完整显示，B / level 3 / 3.1.1.1 / 40 mm 信息可读，底部 10 mm pitch、0.3 mm gap 清楚。 |
| assembly-atlas.png | 六条动作按顺序，A+C 两次 −1 Z 预移在 B +5 Y 抽出前；箭头对应当前移动组，最后单独给出精确 RETURN。 |
| piece-catalog.png | 四件各自单独显示；A 29.70×19.70×39.70 mm、B 19.70×29.70×19.70 mm、C/D 尺寸标签完整。与名义40 mm、单面.15 mm 内退相符。 |
| film-contact.png | 从真实 MP4 解出的六帧分别为起点、第二次预移结束、B 抽出、C 抽出、反向 A 插入和最终复装。字幕、进度和实体状态对应 timeline。 |

修复前截图 `evidence/v3/visual-failure-poster.png` 是实际原输出的副本，不是重画失败示意。修复只将海报大标题加入已有 max_width 适配；没有缩短示例标题来绕过问题。修复命令实跑日志为 `evidence/v3/visual-fix-run.txt`，之后重新打开最终海报确认。最后静态重画保留已经编码的影片和匹配的 timeline，因此 render-manifest 正确标记当次未重新生成 video。

## 成片与几何证据范围

新影片为 H.264、1100×760、12 fps、232 帧、19.333333 秒、无音轨，ffmpeg 完整解码成功。六帧是从最终 MP4 实际提取，不使用编码前帧冒充成片；每帧的解码 RGB SHA 在 `evidence/v3/run/video-inspection.json`。旧两部影片也重新完整解码，记录在 `evidence/v3/current-artifact-check.json`。

画面来自实际制造三角网格，运动来自独立验证的动作证书。箭头和插值只是说明动作，连续无碰撞和逆装配由数字验证器检查，视觉看图本身不证明拓扑、尺寸、最短性或真实打印配合。光照/抗锯齿/渲染平台变化可能改变像素；当前清单绑定当前实际文件，不承诺所有环境逐字节重渲染。
