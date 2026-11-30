# Windows 本地试玩交接

先把交接 ZIP 下载到你的 Windows 电脑，保留原包和同名 `.zip.sha256` 校验文件。另选空目录解压。工程包含派蒙七元素关卡的可编辑源码、构建工具、模拟器工程，以及这一轮已生成的候选与验证记录。

## 核对下载和包内文件

把 ZIP 和校验文件放在同一文件夹，在该文件夹打开 PowerShell。将下面的文件名换成实际下载的 ZIP 名称。

```powershell
$archive = Get-Item '.\paimon-star-cruise.zip'
$expected = ((Get-Content -LiteralPath ($archive.FullName + '.sha256') -Raw).Trim() -split '\s+')[0]
$actual = (Get-FileHash -LiteralPath $archive.FullName -Algorithm SHA256).Hash
if ($actual -ne $expected) { throw 'ZIP SHA-256 mismatch' }
$destination = Join-Path $archive.DirectoryName $archive.BaseName
if (Test-Path $destination) { throw 'Choose a new extraction directory' }
Expand-Archive -LiteralPath $archive.FullName -DestinationPath $destination
Set-Location -LiteralPath $destination
py -3 scripts/package_handoff.py --verify $archive.FullName
```

末行需要 Python 3.10 或更新版本。它对照包内清单逐个读取文件并计算 SHA-256。重建、测试及依赖版本见根目录 README。模拟器工程位于 `assets/project.save.json`，客户端脚本位于 `src/`。

## 核对关卡候选

在已解压的项目根目录执行。候选构建回执指定了本轮的关卡文件和哈希。

```powershell
$build = Get-Content -Raw -Encoding UTF8 exports/candidate-build.json | ConvertFrom-Json
$candidate = Get-Item -LiteralPath $build.file
if ((Get-FileHash -LiteralPath $candidate.FullName -Algorithm SHA256).Hash -ne $build.sha256) {
    throw 'Candidate SHA-256 mismatch'
}
$candidate.FullName
```

若要基于自己的当前版本空白关卡重建，先在官方编辑器中新建并保存空白关卡，把副本导出到独立目录。在本项目根目录执行 `py -3 scripts/build-candidate-setup.py`、`py -3 scripts/build-game.py`，再执行 `node scripts/build-candidate.mjs --base "D:\实际路径\blank.gil"`。重建后从新的 candidate-build.json 读取候选和哈希。

## 给 Windows 本地 Codex 的试玩任务

可以把以下一段交给已打开此解压目录的本地 Codex。

> 阅读项目 README、AGENTS.md、codex_memory.json 和 evidence 中的实际验证报告。读取 exports/candidate-build.json 里的 file 与 sha256，核对本次候选。保留原件，并在项目之外另建试玩副本。记录游戏和编辑器版本。用当前官方编辑器支持的方式将副本作为独立关卡加载。需要本地 MCP 时，先实际启动、列出工具并阅读该工具的 workflow 和 platform-rules，再按真实接口执行。保持游戏活文件写入开关为 0，正式发布由我亲自操作。
>
> 保存编辑器加载画面，记录选用的候选 SHA-256。用正常键鼠输入检查开始、派蒙移动和射击、七元素按键、暂停/继续、胜利、失败与重开。将胜利和失败分局测试。核对七元素图标和反应飘字、派蒙层序、中文文本、边缘遮挡和帧率。逐项记录实际反应效果，特别是冻结前后敌人位置、超载范围与击退、结晶拾取后的护盾、草原核的生成/自然爆炸/火转烈绽放/雷转超绽放及追踪命中。保留日志、截图和失败详情。将实机证据放到 evidence/windows/本次候选完整SHA256/，附上客户端版本、日期、实际操作和观察结果。

包内的证据对应生成候选时的环境。每当修改源码、改用自己的空白底图或重新导出候选，重新计算哈希，把新一轮的实机记录写到新目录。
