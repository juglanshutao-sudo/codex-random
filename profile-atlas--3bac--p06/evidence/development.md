# Design and verification record

**Project owner** P06, Profile Atlas. Target workflow: inspect two or more tags that appear to point to the same block in a color profile, decide whether they legally share bytes, and locate the underlying records or conflicts. The initial uncertainty was whether ordinary profiles actually used exact aliases and whether an independent CMM would expose the same relationship. The acceptance criteria were a real independently generated profile, exact alias and overlap classification, an out-of-bounds example, useful typed values, and a reproducible machine-readable report.

## Workflow evidence and references

Examined 2026-12-02. The direct evidence documents practitioners' tools and file-format requirements. The inference is that one table joining directory addresses, aliases and bounded typed values reduces the need to reconcile a dump manually. We have no user timing study.

| Work examined | What the source or run showed | Capability used here and remaining difference |
|---|---|---|
| [ArgyllCMS iccdump manual](https://www.argyllcms.com/doc/iccdump.html) | Read the concrete `-v3 -t rTRC` workflow for examining a tone curve, the format-warning/strict modes, and `-i` for the v4 ID. This documents a maintained inspection workflow for technicians. | Atlas reports the three signatures behind a reused curve and verifies a present v4 ID. Argyll offers tag selection, more tag details, and searches embedded profiles. |
| [LittleCMS profile I/O source](https://github.com/mm2/Little-CMS/blob/master/src/cmsio0.c) | Read the directory loader's offset, size, overflow and compatible-type link checks. Ran the installed 2.16 library through its public ABI for raw tags, count, signatures and link destinations. | Atlas retains rejected record addresses and can label storage even for private types. LittleCMS has broad compatible-type rules, transforms, and profile construction. Atlas applies a small set of common tag/type checks. |
| [ICC SampleICC/iccDEV profile dump source](https://github.com/InternationalColorConsortium/DemoIccMAX/blob/master/Tools/CmdLine/IccDumpProfile/iccDumpProfile.cpp) | Read the actual code for sorted tag offsets, offset + size vs EOF, gaps beyond aligned size, nonzero padding, and loading decoded tags. | This motivated the V3 byte coverage pass. Atlas distinguishes same-start, different-size blocks and reports overlap witnesses. ICC's tool covers more ICCmax tag types and broader validation. |
| [ICC.1:2022, §§7.2.18, 7.3, 7.4, 10.15](https://www.color.org/specification/ICC.1-2022-05.pdf) | Read the rules for a shared tag data element, size excluding padding, contiguous payload storage, ID masking, and localized records referencing the same string. The format explicitly permits identical offset/size pairs while disallowing partial overlap. | Byte-level acceptance oracle. Atlas checks directory claims and representative payloads. The specification contains many other class-specific and semantic requirements. |

## Stages and checks

| Stage | Question and change | Run and outcome | Outstanding scope at that point |
|---|---|---|---|
| V0 | Can a real CMM produce and independently expose an exact alias? Generated a built-in sRGB profile with LittleCMS and read the original tag table directly in big-endian order. | All of rTRC/gTRC/bTRC gave offset 520 and size 32. LittleCMS exposed gTRC→rTRC and bTRC→gTRC. See [cross-check](littlecms.txt). | Need invalid and partially overlapping ranges, plus user-facing reports. |
| V1 | Built the CLI, half-open range groups, intersection sweep, typed previews, two input fixtures and JSON/text reports. | 11 clean records, nine mapped blocks, zero findings. Altering two directory offsets retained all 11 records and identified both the red/green intersection and the blue record breaching declared/physical bounds. | Initial implementation did not characterize orphaned storage, padding, v4 ID or localized records after the first. |
| V3 reference work | Added v4 coverage/padding and ID verification, per-tag type compatibility on aliases, chromaticity previews and bounds checks across the entire localized table. | The same altered sample now locates the orphaned span [484,520). Directed tests detect nonzero padding, a masked-ID mutation and corruption in the second locale. Eighty deterministic randomized interval directories agree with an exhaustive pairwise oracle on which blocks conflict. | Device-class conformance, additional tag types and color processing belong to specialized engines. Independent review is coordinated separately. |

The practical check compared every raw byte and every native-reported alias in the 11-tag delivered profile and two installed legacy v2 profiles (12 and 5 tags). The [driver](crosscheck.py) works on additional valid profiles passed on its command line. Independent raw reads do not by themselves establish typed semantic correctness. Directed expected values in the test suite check fixed-point white point, sRGB transfer function and curve gamma.

**Checked input identities (SHA-256)**

```text
587e2b6e930323513e444fd22a00a78b7322601fcd79dbd556754e574f26b183  examples/srgb.icc
06ea2664b6c774fc5d512ddba97dddda70c9bd020b6eae900adac7f6594f8497  examples/misaddressed.icc
```

Source inspection used pdftotext and ripgrep. Runtime evidence used CPython, unittest, the LittleCMS shared library and direct byte comparison. No third-party source code was imported into the parser.
