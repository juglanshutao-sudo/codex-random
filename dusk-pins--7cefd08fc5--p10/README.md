# 针幕片场 · Dusk Pins

《最后一扇窗》是一部 12 秒的原创无声定格片。开头，月亮下的屋顶只剩一间亮窗。镜头切进窗框，灯从左扫到右，窗条的影子合拢又分开；最后，一只鸟飞离电线。播放成片，再停在第 50 帧改灯、改针，保存自己的版本。

**[打开工作台](index.html) · [播放原片 MP4](examples/the-last-window.mp4) · [看六帧接触印样](evidence/original-contact.png) · [下载可编辑原片](examples/the-last-window.json)**

**V3 重拍交付** · [改稿完整动画 GIF](evidence/v3/edited-film.gif) · [单镜头 GIF](evidence/v3/shutter-take.gif) · [对应可编辑工程](evidence/v3/workprint-scene.json) · [桌面对照](evidence/v3/v3-desktop.png) · [手机对照](evidence/v3/v3-mobile.png) · [解码实测](evidence/v3/v3-result.json)

在 **The shutters** 首帧展开 **Compare two frames** → **Hold this frame**，拖至第 72 帧。在 **Recorded lamps** 下窗条两侧的影子不同。切到 **Use current lamp on both**，二者会在相同光照下严丝合缝。让参考留在左边，在右半画布压针便可查看改动数量。**Split position** 调整分界，**Clear** 或收起对照栏返回全幅。对照只用于本次观察。**Animation export** 可选择全片或当前镜头，再按 **Export animated GIF** 将当前改稿下载成可分发动画。输出使用工程帧率并按累计时间取整到百分之一秒，播放一遍，保留原片的静止时长。针高检查图和分屏标线均不会进入输出。

![开头的屋顶与针幕工具](evidence/desktop-opening.png)

## 体验

使用支持 Canvas、Pointer Events 和 DecompressionStream 的现代浏览器。原始针床随页面打包，无需外网。已在本地 HTTP 验证；受管 Chromium 禁止 file:// 导航。运行下面的命令后访问 http://127.0.0.1:8010/ 。

```sh
python3 -m http.server 8010 --bind 127.0.0.1
```

1. 点 **Play**，用 **‹ / ›** 或时间滑杆逐帧检查。三个镜头按钮跳转到相应镜头的开头。到片尾自动停住，再按播放从头开始。
2. 在 **The shutters** 镜头内调 **Lamp tilt**。倾角越大，投影越长。切到 **Pin height** 后白色表示高针、黑色表示低针；这张检查图不随灯移动。
3. 选择 **Raise / Lower / Rake**，在针床上点击或拖过。耙子留出间隔齿纹。也可用 Tab 聚焦画面，以方向键移动光标、Enter 压针。会在此帧插入针高关键帧；改灯只会插入独立光位。
4. **Save scene** 下载当前可编辑 JSON。**Open scene** 重新打开并返回第一帧。**Export contact sheet** 输出每个镜头的首帧与中帧 PNG。界面和印样显示的帧号从 1 开始，JSON 和程序采样从 0 开始。编辑示例见 [第 50 帧改灯、耙过后保存的场景](evidence/edited-scene.json)。

## 成片与光照

原片为 192 × 108 根针、每秒 12 帧、共 144 帧。9 个针高关键帧分别指定保持或线性插值，8 个灯位分开插值。第一镜缓移月轮，第二镜整整 48 帧保持针高，第三镜每八帧更换鸟的位置和翅形。视频以最近邻放大至 576 × 324。

每根针取 0–255 的高度，换算成最多 8 格的物理高度。在接收点上，核函数取上游各针减去沿光线的衰减后所余的最大高度。沿光束的采样包含纵向错行、排除自身、边缘截断。印相按针头和针床承影的比例调色。它采用固定纵向斜率和理想化针格；实物的透光缝隙、背面的反向高度和摩擦不在模型中。浏览器可保存工程、印样与 192 × 108 的 GIF。GIF 使用纸色到墨色的 256 色调色板。需要无 GIF 调色的 RGB 帧流或 H.264 放大版时，可用下方 Node 和 FFmpeg 命令。

## 复现

浏览器本身无需安装依赖。复验需要 Node.js 18+、Python 3.10+、Pillow、NumPy、Playwright 及 Chromium。视频渲染和全帧复验需 FFmpeg、FFprobe，MP4 编码需要 libx264。Python 脚本从 PATH 查找系统 Chromium，也可在没有系统安装时用 Playwright 安装 Chromium。

```sh
python3 -m pip install pillow numpy playwright
python3 -m playwright install chromium
python3 v0/probe.py
node tools/check.cjs
python3 tools/browser_check.py /tmp/dusk-pins-check
python3 tools/replay_check.py /tmp/dusk-pins-replay.json
python3 tools/workprint_check.py /tmp/dusk-pins-workprint
```

从原始绘图再制所有针高、原片与离线压缩场景，或把 JSON 路径替换为你保存的场景。此命令以原片的 12 fps 写出；用自定义 JSON 制作其他帧率时，须令 `-framerate` 与 JSON 中的 fps 一致。

```sh
python3 tools/author.py
node tools/film.cjs examples/the-last-window.json | ffmpeg -y -v error -f rawvideo -pixel_format rgb24 -video_size 192x108 -framerate 12 -i - -vf scale=576:324:flags=neighbor -c:v libx264 -crf 18 -pix_fmt yuv420p -movflags +faststart /tmp/dusk-pins.mp4
ffprobe -v error -show_entries stream=width,height,nb_frames,r_frame_rate,duration -of json /tmp/dusk-pins.mp4
```

## 制作与来源

四个界面方案、技术反例与三份 NFB 参照的具体借鉴和差距见 [设计笔记](DESIGN.md)。绘图、故事、工具、视频、接触印样和样例均由本项目原创，使用系统字体，无第三方素材嵌入。源码以 MIT 许可证提供，原创影片与美术以 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 提供，署名 Dusk Pins。版本验证见 [阶段记录](STAGES.md)。

[独立评审和终验记录](REVIEW.md)
