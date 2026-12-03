# Paschal Desk · 节期考日

文献写着“升天节后的首个星期一”。年份已经考定，怎样把这句话换成可核验的具体日期？选教会历表、礼仪节日和前后星期，程序先算复活节，再沿连续日序移动，给出同一天的儒略历和格里历日期。已有日期可以反查节日前后的天数，与推算结果逐日比对。

[打开工作表](index.html) · [桌面图](evidence/desktop.png) · [窄屏图](evidence/mobile.png)

## 离线运行

用现代浏览器打开本目录的 `index.html` 即可。禁止打开本地文件的浏览器可从本目录运行以下命令，再访问 <http://127.0.0.1:8000/>。

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

页面在输入时实时计算。选“核对日期”可选择所写日期的民用历，输入年月日，查看相符或相差的天数。“对照复活节表”把两套算法的结果投到同一种民用历上。每一种结果都能下载 JSON，记录日序、计算约定和输入。全部核心功能在本机运行，无须安装或联网。

Node.js 18 及以上可以单独运行命令行。加 `--json` 可输出与浏览器相同的结构化记录。

```sh
node cli.cjs resolve 1325 julian ascension after mon
node cli.cjs verify 1325 julian ascension after mon 1325-05-20 julian
node cli.cjs compare 2024 --json
node cli.cjs resolve 2025 gregorian pentecost on
node cli.cjs --help
```

## 重新打开核年记录

用“打开并复核已有记录”选择本工具先前导出的 JSON。程序从年份、教会历表、节日、相对星期和待核日期恢复原工作模式，再从头计算。日期、星期、日序、差值或口径有出入时，会列出字段路径、文件值与重算值。上方工作表始终展示重算结果，可再下载作为校订稿。[一次相差一天的旧稿复核](evidence/audit.png)

```sh
node cli.cjs verify 1818 gregorian pentecost before sun 1818-05-03 gregorian --json > docket.json
node cli.cjs audit docket.json
node cli.cjs audit docket.json --json
```

在这个例子中，若把文件的 `result.date.jdn` 从 2385193 改成 2385194，复核会显示该字段相差一天。CLI 对重算一致、发现差异和不可读文件分别返回 0、1、2。浏览器列前 12 处，CLI 提供完整差异。读取范围为本工具第一版格式、最多 64 KiB 的单份 UTF-8 JSON；复核只能证明输入与计算之间的一致性。史料的作者、原件真实性和地域历法仍需编辑考证。

## 一份 1325 年的权利放弃契据

诺丁汉大学特藏的教学材料记录了 John de Wellow 向 Oliver Burdon 出具的一份拉丁文契据。其在位年“爱德华二世十八年”跨越 1324–1325 年，所涉复活节在 1325 年。把这个已经判定的公元年填入工作表，用儒略表选“升天节”“节后首个”“星期一”，可复核馆方给出的结论。[馆藏释读，第 5–6 页](https://rdmc.nottingham.ac.uk/bitstream/handle/internal/311/skills-dating.pdf?sequence=2)

| 推算环节 | 儒略历 | 星期 | 依据 |
|---|---|---|---|
| 复活节 | 1325-04-07 | 日 | 儒略复活节表 |
| 升天节 | 1325-05-16 | 四 | 复活节后 39 天 |
| 契据署期 | 1325-05-20 | 一 | 严格晚于升天节的首个星期一 |

署期对应 JDN 2205154，换成向前延算的格里历是 1325-05-28。用 1325-05-13 儒略历核对，星期也是一，却在节日前 3 天，因此与署期相差 −7 天。

## 计算范围

- 采用狄奥尼修斯式儒略复活节表（公元 532–4099 年）或格里复活节表（1583–4099 年）。计算整数历月与星期；19 年历月周期不等于观测月相。格里表另含世纪太阳、月亮修正及推迟例外。这些表重现所选约定，某地实际庆祝日还需核对当地文献。[IMCCE 的适用范围说明](https://promenade.imcce.fr/en/pages4/440.html)
- 内置棕枝主日 −7 天、受难日 −2 天、复活节 0 天、祈祷主日 +35 天、升天节 +39 天及五旬节 +49 天。采用传统未移庆的节日位置。若当日已是目标星期，“节前首个”和“节后首个”分别移动 −7 和 +7 天。
- 日序使用民用日期正午的整数 JDN。相同 JDN 在两历中指向同一天。2024 年儒略表给出儒略历 4 月 22 日，对应格里历 5 月 5 日；格里表给出格里历 3 月 31 日，相差 35 天。2025 年两表都落在格里历 4 月 20 日。[历算与 JDN 方法，第 15 章](https://aa.usno.navy.mil/downloads/c15_usb_online.pdf)
- 反查中的“罗马改革”处理 1582-10-04 儒略历之后为 10-15 格里历。“英国改革”处理 1752-09-02 之后为 09-14。中间的当地日期报错。连续儒略历、格里历则始终按各自规则解释日期。输入年以 1 月 1 日起算，英国旧式 3 月 25 日年首、在位年和本地节日移庆须先由编辑处理。[英国历法法案第一节](https://www.legislation.gov.uk/apgb/Geo2/24/23?view=plain)
- 选择算法与选择日期标签属于两个独立输入。格里历改革之前显示的格里历是延算参考。输入“英国改革”不会推断宗派、采用哪一套复活节表或地区年首。

## 工程和复核

`calendar.js` 提供无依赖函数。两个入口复用同一实现。浏览器使用本地字体，中文优先 Noto Serif CJK SC / Noto Sans CJK SC。页面与测试数据均在项目内编写，史料只链接并摘要，未附原件图像或第三方脚本。可运行下列复核。

```sh
node tests.cjs
python3 evidence/crosscheck.py
python3 evidence/browser-check.py
```

第一项只需 Node。第二项需要 Python 的 python-dateutil，逐年以其 Julian、Orthodox、Western 三种方法和标准库 Gregorian 序数比较。第三项需要 Python Playwright 和位于 `/usr/bin/chromium` 的 Chromium，启动本地回环服务器，真实操作三种工作模式、无效日期后的恢复、键盘载入、JSON 下载及 390px 窄屏布局，并重新生成五张 PNG。

[实施前封存验收](evidence/acceptance.md) · [六个方向与四种界面方案](evidence/design.md) · [实际浏览器比较状态](evidence/comparison.png)

## 独立验收与本批展示

[已审源码、发现与复验](REVIEW.md) · [批次交付记录](../_lab/batches/20261202-d79ca99cb0/DELIVERY.md) · [作品展览](../_lab/batches/20261202-d79ca99cb0/index.html)
