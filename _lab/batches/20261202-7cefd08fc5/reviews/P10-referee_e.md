# P10 独立评审

评审 ID 为 referee_e，角色为普通项目外部使用者。批次 20261202-7cefd08fc5，审查 V1 冻结提交 c17f4917。2026-12-03 复验。所有运行在冻结目录的临时副本中进行。

## 盲看

先打开桌面开场、编辑中、手机编辑和六帧印样四张原图。屋顶亮窗、近摄窗框和末镜鸟影容易对应三个镜头。针面纹理贯穿三镜。手机把播放和跳镜留在画面下面，调灯和刷子需下滑。窄图上远景窗户略小。此时尚未读源码或说明。

## 实操与实现

- 运行 `node tools/check.cjs` 和 `python3 tools/browser_check.py /tmp/7ce-ref-e/art10`。Chromium 播放、暂停和跳镜后改第 50 帧灯位和针高，新增各一个关键帧。保存再打开，三镜抽查的画布逐像素相同。打开无效 JSON 时仍保留上一张画面。触屏点针成功，390 px 无横向溢出。印样 6 格与同帧原始 RGB 均相等。
- 用 Chromium 单独打开 MP4，在实际 video 元素中从 0 播到 0.54 秒并暂停。运行 `ffmpeg -v error -i examples/the-last-window.mp4 -f framemd5 /tmp/7ce-ref-e/video.md5` 全片解码。ffprobe 报 H.264、576 × 324、12 fps、144 帧、12 秒。
- 对 UI 保存的 edited-scene.json 重跑 README 的 film.cjs 与 FFmpeg 渲染管线。新 MP4 的 ffprobe 仍为 144 帧、12 秒。再次解码，改过的第 50 帧与原片相应帧的 MD5 不同。阴影内核与针高轨、光轨分开。脚本比对 105 个光线样点成功。

## 未闭问题与复验

**中：片尾重播会漏掉首帧。** 从样例 JSON 制作合法两帧样片。frames=2、fps=1，保留首个灯位，以原首尾两张针床作为 frame 0、1 两个 hold 关键，镜头为首镜和末镜、也分别设在 0、1。打开后点下一帧到末尾，再点 Play。350 ms 时界面仍是 `002 / 002 · The departure · Ⅱ Pause`，1080 ms 仍是同一幅。正常第一秒应见 `001 / 002 · The roofs`。studio.js 的 toggle 重置内部帧号后没有重画，tick 在首个时段认为当前帧已经画过。复验需同时核对计数、镜头标题及画布与已知首帧相同，再确认第二秒有正常转场。该问题也影响 12 fps 的原片，只是首帧很短。建议修复后复测。

本次验证运行于 headless Chromium。未在实体触屏或放映设备上测试。

## V3 独立复验 · 018b859f

referee_e 于 2026-12-03 复验。先看同一工作台的桌面、390 px 手机最终截图。保持帧在左，实时帧在右，窗口光照变化清楚，图下方有两个帧号、针差计数和灯位。窄屏的动画导出需下滑至调针工具之下。

**关闭 V1 末帧重播漏首帧。** 在冻结版副本重新运行原独立浏览器反例 `python3 /tmp/7ce-ref-e3/probe.py`，350 ms 为 001 / 002、The roofs，1080 ms 为 002 / 002、The departure。再跑 `python3 tools/replay_check.py /tmp/7ce-ref-e3/timing.json`，两次画布 SHA-256 前八位分别为 a6275246、c22cd9a0，分别与手动停在首帧和末帧的画布一致。2080 ms 停在末帧。

**新编辑和交付。** 在末镜第 98 帧用 Lower 点针，把灯调到 −70°，下载 JSON，刷新后导入，在第 98 帧切回 Pin height，画布与下载前逐像素相同，灯位仍为 −70°。另从该改版下载 Current shot GIF，用 Pillow 读到最后一帧，共 48 帧、192 × 108。运行 `python3 tools/workprint_check.py /tmp/7ce-ref-e3/film`，另一次编辑的独镜、整片由 FFmpeg 逐帧解码得到 48 帧 / 4 秒、144 帧 / 12 秒，与工程渲染 RGB 的单通道最大误差 3。比较同一针床的第 49 与 72 帧时显示 0 根针改变，统一灯位后画面相同；改针后的对照则报告 821 根。原 MP4 在 Chromium 的 video 实际播放到 0.568 秒。结论为本轮复验通过。环境为 Chromium 软件渲染，未做实体放映测试。
