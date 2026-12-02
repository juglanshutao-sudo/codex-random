# P06 独立数字验收

评审代理 `/root/review_repro`。审查提交 `b9764e72df70db77c3ac88036561d5488624bdc7`。依 Git 树逐文件核对当前项目（后置绑定提交号的顶层 project.json 除外）；本轮受测源码、输入、冻结结果均与提交一致。运行环境为 Python 3.12.14，Linux x86-64，ReportLab 4.4.9、PyMuPDF 1.26.6。

## 样曲工作流

在项目目录运行 `python -B verify.py`（5 项通过），然后执行 `python -B stripwright.py render examples/lantern.json /tmp/review_repro/p06`，再以输出 project.json 重开导出至另一目录。两次导出的全部十个文件彼此及与正式 evidence/lantern 逐字节一致。另以 `--cap 0` 固定时值，24 音留 22 音；放开窗口，3 音各移 1 格，全部保留，时移平方和 3。

## 独立排谱、印刷与声音检查

`python -B reviews/acceptance_oracle.py /tmp/stripwright-new-output`（输出路径须是新的）。用种子 17177 生成 300 个五音短句，分别穷举每音的删去或窗口内安放选择，保持音序并检查同音间距。255 个可行例的最少删音数和最小平方时移完全一致；另 45 个硬锁不可行均被拒绝。

另一输入通过 CLI 从 CSV 导入，锁定 C4、C6，主动静音 D5，将最后一个音从 104 拍格改为 106 并保存新稿。实际 PDF 页面 210×297 mm，两个裁切段里的孔心按页面原点计算为 (26.0000, 48.5000)、(48.0000, 136.5000) mm，与输入独立推导相符。独立读取标尺为 49.999986 mm。原谱及改谱 WAV 均为 11025 Hz、189217 样本；在三处音头取 2048 点 Hann 窗，原谱主频为 263.78、586.78、1044.36 Hz，改谱中间整窗为零，其余两音保持。符合 FFT 分辨率与 C4/D5/C6 的理论音高。[原始输出](acceptance_raw.txt)

## 印刷盲看与验收范围

首次视检查看提供的真实 lantern-page.png，再读取作者说明。黑白双条直切线与留白清晰，编号、进带方向和 50 mm 线可辨；小字适合原寸打印，在小缩略图难读。还重新渲染上述自建工程，打开新生成的纸带及校准 PDF 光栅图，确认剪切边框、跨段余量、校准五组重复孔及刻度文字完整。实体打印的缩放误差、机芯连击间距与人耳盲听偏好此次没有实测，数字结果不能回答这些问题。[自建纸带](acceptance-page.png) · [自建校准条](acceptance-calibration.png)

数字工作流及登记的有序整数窗口优化通过。本次未检出阻断数字使用的问题。

**纸稿辨识改进。** 在默认与 `--cap 0` 两个实际 PDF 中，页眉都只显示通用名称 `Stripwright / punch score`，纸稿离开目录后缺少曲名及编曲窗口标识。建议 P06 在纸面注明可辨识的工程名称和版本设置，再用两份导出物检查；此可用性问题不影响已核验的孔位和声音。

尝试通过环境内 FFplay 打开 arranged.wav 时，ALSA 找不到声卡且 PulseAudio 无法连接。声音验收限于真实文件的数字解码、频谱与静音时间窗；没有获得可用于盲听的声学播放。

## V3 纸面辨识与窗口选择

核对提交 `4c6c0cc38b80b2e136f0017d8165d51283046e0e`，运行 `python -B stripwright.py render examples/lantern.json <新目录> --cap 1` 及 `--cap 0`。逐一解析并光栅化新 PDF 页眉。两份谱面和两份校准纸均印有清晰的中文曲名「Lantern / 灯尽」。一格版本的标识为 5b86cf1e7e，零格版本为 3ccd8dcd69，分别印有对应的窗口。原纸稿辨识问题已关闭。[一格版实印标识](acceptance-cap1-header.png) · [零格版实印标识](acceptance-cap0-header.png)

`python -B stripwright.py frontier examples/lantern.json` 给出 (上限,孔数,时移平方和) 为 (0,22,0)、(1,24,3)，与相应实际 render 一致。另执行 `python -B reviews/acceptance_frontier.py /tmp/strip-frontier`，使用种子 66440 构造 24 份四音随机输入，独立穷举所有删音/落格组合，再按窗口依次提取目标值改变的点。24 份结果和 CLI 逐项一致。复跑随附 5 项验收通过。数字排谱与导出最终通过；实体机芯和声学播放范围仍如上。
