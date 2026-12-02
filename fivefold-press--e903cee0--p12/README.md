# Fivefold Press · 五重版画

三张 A4 原创几何版画以相同的胖、瘦菱形刻出翅果、潮汐等深线和晶体解理。使用五组直线的偏移量选取图案，再用窗口中心和以毫米为单位的边长决定画面。生成器导出可分层编辑的 SVG、配方与逐块面积表。打开 PDF 选择 A4、原尺寸打印，右下方尺线应量得 20 mm。

![Three A4 studies of seed wings, depth contours and crystal facets](evidence/series.png)

[Print the three-page folio](editions/three-studies.pdf) · [Samara SVG](editions/samara/plate.svg) · [Soundings SVG](editions/soundings/plate.svg) · [Cleavage SVG](editions/cleavage/plate.svg)

## Pull a print

Python 3.10+ with its standard library. Run inside this project. Supply a fresh output directory.

```sh
python3 press.py samara /tmp/first-impression
python3 press.py samara /tmp/second-impression --offsets .1 .2 -.1 .05 -.25 --center -1 2 --edge 18 --palette soundings --register .4 -.3
python3 press.py cleavage /tmp/cartwheel --offsets 0 0 0 0 0 --resolve
python3 -m unittest -v
```

- Choose **samara**, **soundings** or **cleavage** to set the motif and its starting composition. Switch the ink set independently with `--palette`. Change `--register DX DY` to shift the illustration pass horizontally and vertically by up to 1 mm.
- Set **five phases** in [−1,1] whose sum is integral. If you increase one phase by .05, decreasing another by .05 preserves the sum. Changing phases can rearrange the tile neighbors. `--center X Y` pans the crop in units of one rhomb edge, with positive y down. `--edge MM` accepts 5–80 mm and changes magnification.
- A **multiple crossing** happens when three or more grid lines meet. Ordinary two-family dualization would give ambiguous cells there. The command diagnoses these crossings in the crop search neighborhood. `--resolve` retries with a small deterministic, sum-preserving displacement of all five families. The recipe lists requested and effective phases, the shift magnitude and the actual window. The repaired choice is one valid nearby grid.
- Open **plate.svg** in Inkscape to toggle Paper, Block, Detail and Key. The layer called Key holds the title, finished-crop counts, physical scale and pass shift. The 182 × 208 mm image starts 14 mm from the left and 30 mm from the top of the A4 sheet. Both ink passes are clipped to this window.
- **tiles.csv** lists each rhomb with positive area inside the crop, including partial rhombi at the edges. Coordinates use millimetres relative to its upper-left corner. Each row has its two originating grid families and line numbers, five-integer base cell, shape, ground ink, boundary flag, actual visible area and four uncropped corners. Match `tile` to the polygon ID in the SVG. The area column describes the underlying tile geometry before illustration or tiny seam-covering strokes.
- **recipe.json** records settings sufficient to repeat the command. The sample bundles in [editions](editions) support byte comparison on the research host. PDF readers and SVG viewers can render system fonts differently.

## Make a set of film positives

```sh
python3 press.py samara /tmp/press-films --films
```

The `films/` directory holds a black positive for each named pigment used by the drawing. Open `inks.json` for the target RGB colors and registration coordinates. Print each positive on suitable clear film at 100% on A4. Black selects the region for that ink. Paper color is supplied by the stock. All the positives include the chosen motif displacement and share four registration crosses. Align the crosses, then mask the crosses and film label when transferring the finished artwork to the sheet. The key ink also carries the typography.

Each positive paints the selected color black and knocks out later opaque shapes with white in the same stacking order as the master. This preserves the vein cutouts in Samara and the overlaid contour lines in Soundings. The demo assumes opaque spot inks and butt registration. The RGB targets describe the design colors; choose and test physical inks on the intended stock.

[Download the seven Samara positives](editions/samara-films.zip) · [See the composite and its seven films](evidence/films.png)

## How the grid becomes an image

Let uᵢ be the unit vector at i×72°. Lines satisfy x·uᵢ+γᵢ=n. A mesh between lines has five integer floor labels kᵢ. Its dual vertex is Σkᵢuᵢ. A regular intersection of families i and j has four adjacent meshes. Their labels differ by one step in i or j, so their dual vertices bound one equal-sided rhomb. Neighboring families yield a 72° acute angle and the other pairs yield 36°.

To bound the search, Σuᵢuᵢᵀ=(5/2)I. Each strip floor differs by at most one from its unrounded value, hence the projected rounding displacement is at most five edge lengths. Expanding the crop's circumscribing circle by this bound includes intersections for tiles grazing any page edge. Each resulting quadrilateral is then clipped against all four window edges to compute its visible area. The program checks the total against the exact window area.

The motifs use a rhomb's long and short diagonals as drawing axes. Ground color also depends on world coordinates, tile family or strip index, depending on edition. Panning through a fixed grid retains its spatial palette. All illustrations, engraving and software were made for this project. The regular pentagrid construction is established mathematics. Required external data and fonts bundled with the project: none. DejaVu is requested with generic fallbacks. The printed PDF embeds font subsets.

[Design decisions and comparisons](docs/design.md) · [Development and print verification](docs/iterations.md) · [Geometry](grid.py) · [Print plates](plates.py) · [CLI](press.py)

Batch 20261201-e903cee0, project P12. Lead /root/p12.
