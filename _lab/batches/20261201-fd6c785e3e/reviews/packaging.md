# Independent packaging audit

Frozen revision `6508137260ea2da32ac4736f058e00f24356a547`, batch `20261201-fd6c785e3e`. I extracted the 16 Git trees into an independent temporary directory. The projects contain 437 tracked regular files totalling 8,012,463 bytes. All 189 repository-relative Markdown links in the project READMEs resolve, including the two directory links in P14. Cross-project links from the P01, P02 and P07 iteration notes also resolve to tracked batch review files and the indicated headings. The largest file is P13’s 560,114-byte `examples/thaw-long.wav`. The scan found no LFS pointers, caches, installation trees, tracked credential material or personal home-directory paths. P06's pre-fix test transcript contains the generic checkout prefix `/workspace/codex-random/`. No live hosted download was checked at this prepublication revision.

## Findings

No release-blocking packaging defect surfaced. P09 could make its optional maintainer workflow reproducible from the README by documenting the source font and extractor invocation. `python assets/extract.py /usr/share/fonts/truetype/noto/NotoMusic-Regular.ttf` with fontTools 4.61.1 and Debian `fonts-noto-core` 20201225-2 reproduced `assets/glyphs.json` byte for byte. The source TTF SHA-256 is `fdf04893f04fabd36261bc5fb4fb2b0ae4da268286318ab8919f34b3e3458397`. The outlines and their complete OFL notice are present. Normal score rendering uses the included outlines.

## Deliverable checks

- FFmpeg decoded all six P09 MP3s and four P13 WAVs in full. Both PDFs reopened with Poppler, all ten PNGs passed Pillow verification, and the MIDI file contained four music tracks plus its conductor track. All 87 JSON files parsed. P03’s gzipped trial table contained 5,280 complete records.
- P05’s original authored fixture generator rebuilt both packaged Blorb files byte for byte. The executable, cover, sound and text are embedded in the shipped playable bundle. The temporary comparison program documents extraction against upstream blorbtool and FFprobe.
- P09’s demo builder regenerated the score PDF, MIDI and all six MP3s byte for byte. NumPy and ReportLab are declared. Optional verification uses PyMuPDF, and demo MP3 encoding uses FFmpeg/libmp3lame. The score PDF references five standard PDF fonts without embedding font programs.
- P10’s three-page PDF embeds seven subsets from DejaVu, Liberation and Noto. Their notices are tracked with the packet. Its self-contained HTML, SVG, full cutting schedule and verification inputs are present.
- All three P12 screenshot hashes match the capture records. The screenshot script specifies Xfce Terminal, X11, DejaVu Sans Mono and ImageMagick. The authored maps and ASCII art ship separately from these optional capture tools.
- P13’s source generator and all three score renders reproduced the four shipped WAVs byte for byte. The source synthesis code is present and the README identifies the composition and samples as original. NumPy is declared, and the external FFmpeg check is documented.
- Each project includes a complete MIT license. Core dependencies and optional native tooling are distinguished in the affected projects. P03/P04 optional figures use Matplotlib, P06's native interchange check uses GROMACS, and P07's independent caption checks use FFprobe and Playwright with system Chromium.
