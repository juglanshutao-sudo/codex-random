# 独立复验脚本

项目自带的验证器从各项目根目录启动。此处另外保留评审者运行的跨项目探针。为避免操作当前工作区，请先把本目录复制到临时目录，然后在其下创建数据目录。

```sh
work=$(mktemp -d)
cp -R _lab/batches/20261201-7ef6eccb27/review-tools/. "$work"
mkdir "$work/products" "$work/release-products"
git archive 049e542f55b881af4c82c8a9e4d5e806e8b31b24 -- branch-buffer--7ef6--p11 metric-lexicon--7ef6--p12 umbra-score--7ef6--p15 palette-apprentice--7ef6--p16 | tar -x -C "$work/products"
git archive 974b65ccf6c8fa0cb21f66c2400716c6a72a5076 -- jury-carousel--7ef6--p13 hinge-lantern--7ef6--p14 | tar -x -C "$work/products"
git archive da354ed01579e2bb8232731a041492b2af9bb7f3 -- branch-buffer--7ef6--p11 metric-lexicon--7ef6--p12 umbra-score--7ef6--p15 palette-apprentice--7ef6--p16 | tar -x -C "$work/release-products"
git archive c80984bf1ba439701f9f4e634b186be7629beab6 -- jury-carousel--7ef6--p13 hinge-lantern--7ef6--p14 | tar -x -C "$work/release-products"
python3 -B "$work/systems/review_probe.py" 11
python3 -B "$work/final-systems/review_probe.py" 11
python3 -B "$work/visual/review_probe.py"
python3 -B "$work/final-visual/release_probe.py"
```

系统与创作工具的探针接受 11、12、15 或 16。浏览器验证需要 Chromium、Python Playwright 和可用的本机回环连接。图像项目的依赖见对应项目说明。V1 探针会触发当时报告的旧问题，提交和版本的对应关系见各项目的独立报告。研究项目的独立审查文件中保留了其各自的命令与反例。
