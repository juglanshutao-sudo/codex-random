# Development record

| Stage | Version / SHA-256 | Goal and implementation | Result and remaining work |
| --- | --- | --- | --- |
| V0 | 0.1, checks/v0_sparse.py, f7a6128284d4e7827354ec0d7d5094b8516b6aae17a7b5fa6790af3668367822 | Manually encoded two address widths, two extreme addresses, one matching overlay. Tested sparse addressing independently of any writer. | Recovered bytes 01, 02, AA in a 4 GiB span using three dictionary entries, with agreement at address 1. [Run](evidence/v0.json). The probe covered one agreement and had no entry/count/format journal. |
| V1 | 1.0, mosaic.py, 9b2aa3f2c378cbd1c102faf51a6e9064c41d9e9e9017e5b991b8d94b0d8a0862 | Added typed record parser, boundary sweep, full contradiction witnesses, entry consensus/override, sparse map and reproducible canonical writer. | Eight test groups passed, including 300 seeded oracle comparisons. GNU objcopy 2.44 independently extracted the 24 expected bytes. Clean/conflict snapshots and the canonical image are under evidence/. Interoperability evidence currently covers one compact GNU example. Independent review pending. |
