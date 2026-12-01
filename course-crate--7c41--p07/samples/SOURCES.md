# 公开样本溯源

以下四个原始文件于 2026-12-01 UTC 经 GitHub 读取。Git blob 校验使用 sha1("blob " + 十进制字节数 + NUL + 文件字节)。包内未加载或执行代码。

| 随附文件 | Git blob | 上游原文件 |
|---|---|---|
| adapt-1.2-imsmanifest.xml | a8f90695c353c0f5a6a2a24a33975055f98190d8 | [Adapt Learning SCORM 1.2 模板](https://github.com/adaptlearning/adapt-contrib-spoor/blob/master/scorm/1.2/imsmanifest.xml) |
| moodle-validscorm.zip | 5d00afb071036948acdb2d61dbcceeb37b203eb9 | [Moodle mod_scorm](https://github.com/moodle/moodle/blob/main/public/mod/scorm/tests/packages/validscorm.zip) |
| moodle-badscorm.zip | b2c52b60439d1d134365017a0b8f62d01e8fa0c4 | [Moodle mod_scorm](https://github.com/moodle/moodle/blob/main/public/mod/scorm/tests/packages/badscorm.zip) |
| moodle-invalid.zip | f7fc62c0819e73255d855615da6e0c98ede91aa2 | [Moodle mod_scorm](https://github.com/moodle/moodle/blob/main/public/mod/scorm/tests/packages/invalid.zip) |

Adapt Learning 项目的包元数据标记 GPL-3.0。Moodle 项目使用 GPL v3 或后续版本。以上原始素材保留上游许可，附 [GPL v3 全文](COPYING)。[Adapt 包元数据](https://github.com/adaptlearning/adapt-contrib-spoor/blob/master/package.json) · [Moodle 许可](https://github.com/moodle/moodle/blob/main/COPYING.txt)

adapt-control.zip 是上游模板与本地占位 HTML 的组合。museum.zip 与 museum-missing.zip 由本项目原创的 make_demo.py 生成，作为带共享资源的课程示例和缺件对照。
