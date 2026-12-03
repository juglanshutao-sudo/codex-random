# P11《潮汐从灶台来》终审

独立评审 art_review，无 Dot，批次 20261202-ad336fbe1d。2026-12-03，基线 58334d2a8634f351a2dd65aa49fef8ac58c4ef5e，对照 1fe26d3d。Debian Linux、Python 3.12.14、Chromium 156、ffplay/FFmpeg 7.1.5、Node 24.22.3。本人做过上轮操作评审，为本批独立代理；没有可供本代理辨听的音频回传。

**工程结论。** 我让港口音轨首次请求返回 404，恢复媒体后从原页点击播放，状态变为“播放中”。又重新执行原来的失败顺序，先从右场跳转至“扣”，再切回失而复得的左场，原页重新发起媒体请求并在 42 秒以后继续播放。匿名页在 320 px 下可用；第六段在正序请求 one→two，在反序请求 two→one，揭晓后两版均能播放 dry。在两个会话分别实际按 A、B、停止、揭晓、听原声与导出；JSON 同时保留了揭晓前输入与后续编辑。我填的文字仅为表单测试标记。原来无法恢复的故障已关闭。[浏览器脚本](p11_final_browser.py) · [实际请求、时间与听记回执](p11-final-browser.json)

**音频成品。** 我解码了六组共 18 份 FLAC，将各组的 one、two、dry 分别与成品母带及共享干声按整型帧截取、施加公布增益的结果逐样本比较，18 份最大差值全部为 0。每个锚点在窗口第 4 秒进入，干声从同编号原创源文件逐样本复现。六组时长 9.21–10.98 秒，各有四秒的前后环境。另用 ffplay 真实播放短样和 V3 合演尾声，回采的两段 960000 帧与一段 432000 帧均与源一致。六处可供反序比较的真实上下文和首次揭晓前自由作答，使作品具备复听同一声音的操作条件。[独立音频检查](p11_final_audio.py) · [六组读回](p11-final-audio.json) · [播放回采](p11-final-playback.json)

**固定模型的研究结果。** 我从两个 Git 版本实际解码厨房 WAV，同样解码 V3 港口 WAV；再次用固定英文提示、同一量化 CLAP 权重对每份作品前 170 秒做 17 个不重叠的十秒二选一判断。V1 厨房判为厨房 5/17，平均厨房分数 0.361806；V3 为 4/17、0.275502。V3 海港判为海港 17/17，平均厨房分数 0.026951，海港 WAV 与旧版指纹相同。厨房谱从 34 项增至 53 项。作者所写“这项模型测量没有显示厨房辨识改善”与复跑完全相符。有关场景含义的更强判断没有测量支持。无对白的音景、声场二选一、听者辨认同一动作，是不同的任务。[逐窗复算与 WAV 指纹](p11-final-model.json)

复跑模型用 `python -B p11_final_model.py`。默认加载该批 audio-check/classify.mjs 和相邻 model 目录。可用 `--runner`、`--model`、`--node` 指定路径，或设置 CLAP_RUNNER、CLAP_MODEL、CLAP_NODE。把 Node 依赖 @huggingface/transformers 3.8.1 安装在分类脚本可解析的模块目录。model 需包含 Xenova/clap-htsat-unfused 修订 c28f2883575e590e04d3146ff0713c2448d691ba 的分词器、配置和 onnx/model_quantized.onnx，该权重 SHA-256 为 3f559313ec268518193101007fc0569ee4b2cfac03e369091c50adb4795f5c5d。脚本检查分类程序与批次发行版相同，并校验权重。本次实际调用 `python -B p11_final_model.py --runner /workspace/prep-ad33/hearing/classify.mjs --model /workspace/prep-ad33/hearing/model`。[复跑脚本](p11_final_model.py) · [固定模型文件](https://huggingface.co/Xenova/clap-htsat-unfused/tree/c28f2883575e590e04d3146ff0713c2448d691ba)

**验收判定。** 音频、相位与时间位置、四种监听、故障恢复、六处匿名反序及听记导出，在声明的数字交付范围内可验收。厨房可辨性提升没有代理模型证据。六位真实听众能否在无提示时达到至少 4/6 分别说对地点、3/6 认出共同动作，均缺证；本次播放和模型复算不计为主观试听或人类样本。
