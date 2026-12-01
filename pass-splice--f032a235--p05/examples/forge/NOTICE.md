# FORGE 78B-32 示范数据的来源与加工

John McLennan（University of Utah），2021，*Utah FORGE: Well 78B-32 Daily Drilling Reports and Logs*，Energy and Geoscience Institute at the University of Utah，Geothermal Data Repository。测井数据由 Schlumberger 产生。数据集页面将该发行标记为 CC BY 4.0。署名要求适用于本目录的 LAS、来源表及相应报告中的数据。[数据集](https://gdr.openei.org/submissions/1330) · [DOI](https://doi.org/10.15121/1814488) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

下载项 “FORGE Well 78B-32 Porosity and Resistivity Logs.zip” 含 2021 年 7 月记录的两个独立 LAS 1.2 件，文件名分别有 Main Pass 和 Repeat Pass。两份文件头均给出 FORGE 78B-32、API NRC 42-00090-03 和测深基准 LMF=KB。摘出 3199.5–3205 ft 的 DEPT、GR_STGC、CALI、PHIX，按文件原始深度顺序保留所有落在区间内的记录及原数值字串。节选改写成最小 LAS 2.0 头并重算起止深度。主测覆盖全部 12 个深度，复测从 3200.5 ft 开始。两者均为真实测量的格式转换件。归档源行和原件 SHA-256 在 [origin.csv](origin.csv)，输出表行号指向本地节选。

项目随附[未经修改的原始 ZIP](FORGE_78B_32-01-154928.zip)，便于离线复算全井段。ZIP 及其中原测井曲线亦按上述归属和 CC BY 4.0 条件使用。也可在项目根目录重新获取上游 ZIP，并在新目录重建节选来比对。

```sh
curl -fL https://gdr.openei.org/files/1330/FORGE_78B_32-01-154928.zip -o /tmp/forge-78b32.zip
python -B tools/project_forge.py /tmp/forge-78b32.zip /tmp/forge-excerpts
diff examples/forge/main.las /tmp/forge-excerpts/main.las
diff examples/forge/repeat.las /tmp/forge-excerpts/repeat.las
diff examples/forge/origin.csv /tmp/forge-excerpts/origin.csv
```

投影脚本检查整个 ZIP 的 SHA-256（f691f38279c40193c89a82183570262211ab38b150cddeee792c7cf48d0261d9）。无需网络即可用随附节选重跑拼接。
