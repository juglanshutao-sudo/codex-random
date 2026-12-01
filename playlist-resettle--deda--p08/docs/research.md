# 搬库工作的依据

2026-12-01 查阅。以下均为设计参照，代码、音频和歌单由本项目独立编写或生成。

|参照与查阅范围|借鉴与当前差距|
|---|---|
|[beets Playlist Plugin](https://docs.beets.io/en/stable/plugins/playlist.html)，auto、relative_to、目录分隔及查询顺序|相对路径的基准必须明确；导出统一相对歌单目录。beets 可借助搬动事件持续更新歌单，本工具专注事后恢复。|
|[MediaMonkey 5](https://www.mediamonkey.com/wiki/WebHelp:Adding_Existing_Files_to_the_Library/5.0)，Locate Moved/Missing Files、扫描后确认|先扫描再确认。MediaMonkey 有库记录可辅助对照，本工具起点只有一个清单，路径相同也无法保证音频内容相同。|
|[RFC 8089](https://www.rfc-editor.org/rfc/rfc8089)，file URI、文件系统编码、附录 E 的盘符及 UNC|解码 file URI；普通路径中的百分号按原文处理。仅按历史路径文本推断文件，不访问远程主机。未覆盖历史系统使用的全部 URI 变体。|
|[Mp3tag 使用者整理曲库的记录](https://community.mp3tag.de/t/preserve-playlists-when-editing-file-name/62581)，文件名清理后的失联及重建曲目分组|实际工作会同时移动目录和改名。V1 处理目录迁移，同名的现场版与录音室版必须裁决；完全改名且无同名候选时会阻止导出。|

## 探查与验收

V0 先测试“多比一个父目录，是否就能放心消解重复曲名”。固定三个同名文件，改变旧路径中保留下来的父目录数量，基线为单凭文件名。实际 3/2/1 层后缀分别保留 1/2/3 个候选。只剩一个文件名时也应在预演中显示依据。原始输出在 evidence/v0.txt。

V1 以带 EXTINF 的五条曲目为验收输入。重复曲目保留两个位置，同名的不同录音只能手选，改了候选后旧迁移簿不能导出。将整个新库改名后再读歌单，并逐条解码原生 PCM。任何次序、元信息或路径错误均使演示失败。详细输出在 evidence/v1.txt。
