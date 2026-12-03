# 在 OBS 中复验迁移

样本使用 OBS Studio 30.2.3（Debian 构建 30.2.3.1-3）、内建 image-source / obs-ffmpeg 插件和 obs-websocket 5.5.2。运行环境是 Linux x86-64、Xvfb、Mesa llvmpipe。两个 192×108 图卡由本目录的 Python 脚本绘制，1 秒 15 fps MPEG-4 测试视频由 FFmpeg 的 testsrc2 生成。所有媒体均可本地重新生成。

## 复查

1. 在项目根目录按主 README 的命令，在当前主机重新生成修复副本。输出包含本机媒体的绝对路径。
2. 打开 OBS 的「场景集合 → 导入」，添加该 JSON，确认检测程序为 OBS Studio，点击「导入」。如果已有同名集合，OBS 会给新副本加编号。选择刚导入的集合。
3. 用「工具 → WebSocket 服务器设置」开启本机测试实例，记下端口和密码。使用已安装 Pillow 和 websockets（支持 sync 客户端）的 Python 环境，从项目根目录运行以下命令。把「Rehome Studio 2」换成实际的导入名称。这里的两个 Python 包只用于 OBS 核验。

```sh
python -B native/verify_reopen.py --port 4455 --password "$OBS_TEST_PASSWORD" \
  --collection 'Rehome Studio 2' --repaired /tmp/repaired.json \
  --destination /tmp/rehome-frame-check
```

脚本通过 OBS 的 GetInputSettings 读取真实来源属性，通过 GetSourceScreenshot 获取源帧。两张图片逐像素核对 RGB 通道，容许最大差值 2。视频循环播放，六次采样应出现至少两个不同帧且媒体状态为 PLAYING。远端项在场景中默认隐藏，其 URL 与本地文件开关会逐项核对。生成的 JSON 包含输入副本的 SHA-256 和本机路径。

## 原生输入来源

测试时在一个全新的 OBS 配置中，从默认 Untitled 集合运行下列命令。脚本向 OBS 发送 CreateSceneCollection 和 CreateInput 请求，实际打开旧目录下的媒体，并借助集合切换触发 OBS 原生保存。Linux 桌面通常在 `~/.config/obs-studio/basic/scenes` 保存集合，也可用 XDG_CONFIG_HOME 启用单独的配置。

```sh
python -B native/create_fixture.py --port 4455 --password "$OBS_TEST_PASSWORD" \
  --old-directory /tmp/rehome-new-run/old-media \
  --scenes-directory "$XDG_CONFIG_HOME/obs-studio/basic/scenes" \
  --output /tmp/rehome-new-run/original.json
```

启动 OBS 前可令 XDG_CONFIG_HOME 指向一个空目录，并在新配置中先完成首次启动。脚本会创建名为 Rehome Studio 的集合，复跑时可使用另一份独立配置。单独再生图卡及测试片：

```sh
python -B native/make_media.py /tmp/rehome-new-run/generated-media
```

`samples/original.json` 是 OBS 自动保存的原件。`native/menu-export.json` 是同一场景在 OBS「场景集合 → 导出」所得的另一份原件。菜单导出按源名更改了 sources 排列。将两份文档的 sources 按 UUID 排序后，两个完整的 JSON 对象相等。依据某份文档的源索引录入人工绑定时，应以该份文档的预检报告为准。

`native/import-dialog.png` 记录自动保存原件修复后的 GUI 导入，`native/reopen.json` 和三张 OBS 源截图记录实际打开后的图像与视频核验。证据中的绝对路径属于当次运行。

## UUID 规则的冷启动复验

`native/isolated_reopen.py` 在 Linux 的独立 Xvfb 中使用一次性 OBS 配置，从场景目录真正打开修复副本，并用 OBS WebSocket 取得源 UUID、渲染图像和媒体播放状态。需要 Xvfb、OBS 和上面两个检验用 Python 包。使用已安装到 PATH 的 Linux 程序，可执行以下命令。两个输出目录请用新的路径。

```sh
python3 -B tests/uuid_replay.py --save /tmp/obs-uuid-example
python3 -B native/isolated_reopen.py /tmp/obs-uuid-example/fixed.json /tmp/obs-uuid-frames
```

实验中使用 Debian 解包程序，向上一条命令补充 `--obs /tmp/lab09-pkgs/root/usr/bin/obs --xvfb /tmp/lab09-pkgs/root/usr/bin/Xvfb --install-prefix /tmp/lab09-pkgs/root/usr`。实际冻结输出为 [reopen.json](../evidence/uuid/obs/reopen.json)，同目录保存了当时的两张图卡和视频帧。
