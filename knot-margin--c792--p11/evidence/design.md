# Print design and public evidence

## Four directions considered

| Direction | Composition, material and interaction | Decision |
|---|---|---|
| Natural-history folio | Fine evergreen line, warm rust trace, generous central type and botanical plate. Enter at a solid wedge, return to a small ring. | Selected. The maze stays usable in monochrome and still gives the central illustration priority. |
| Railway diagram | Paired rules, numbered stations and brightly differentiated stretches around corners. | Stops along the route would disclose parts of the puzzle. |
| Linocut broadsheet | Broad black walls, compact compressed lettering, white channels. | Attractive at poster size. Reduced channels leave less room for a pencil on A5. |
| Textile sampler | Colored bands with alternating warp hatches and stitched gate marks. | Hatching competes with the wall breaks after reduction and on office printers. |

The print directions were compared by composition, ink use, pencil clearance, and separation from the center. The native codex-designer skill and design methodology from the batch checkout guided the comparison and actual render inspection. No separate graphical user interface is part of this tool. The export contains original generated vector geometry. The optional folio includes an original schematic hand-coded botanical drawing.

## Demand and existing workflows

Two public conversations give direct evidence of related tasks. In a maze-generator feedback thread a user described regrouping SVG lines in Inkscape, reported misregistered starts and an answer crossing walls at corners, and requested more print-friendly colors. In an earlier discussion a user asked the creator how to export answers for teachers' printables. These are individual reports about other tools. The specific demand for an annular book margin is a design hypothesis. [Generator feedback](https://www.reddit.com/r/mazes/comments/1mzwkzn/try_my_maze_generators_and_tell_me_what_you_think/) · [Teacher printable request](https://www.reddit.com/r/mazes/comments/m66zed/my_hand_drawn_weave_maze_generator_in_action_it/)

A book artist can generate, place, add artwork, print, then register a matching answer. Repeating the same coordinates in both files avoids manually retracing the answer or fixing a chord across a miter. The blank center remains available for the artist's own page.

| Source inspected on 2026-12-01 | Documented capability | Difference in the workflow |
|---|---|---|
| [Codebox Maze Generator](https://codebox.org.uk/pages/maze-generator) | Offers masks, four grid geometries, deterministic seeds, ten perfect-maze algorithms and SVG with or without the solution. | Masking can reserve a center. Our physical annulus, matching angular divisions at each inset and full winding constraint are explicit inputs to the construction. |
| [MazeGen Puzzle Book Maker](https://mazegen.org/maze-puzzle-book-maker/) | Produces 2–24 puzzles with an optional answer-key sequence, downloadable SVG, and browser print. Its guide describes dependence on page size and print margins. | Its focus is a pack. We export one trim-sized leaf and a separate transparent line for registration on a composed page. |
| [OneKDP Maze Generator](https://onekdp.com/tools/maze-generator) | Describes eight paper presets, repeatable variants, numbered puzzle/answer pairs, SVGs and combined or separate PDF. | Offers more batch publishing options. Our workflow defines the artist's own trim, physical border thickness, start edge and winding. |
| [Jamis Buck, Recursive Backtracking](https://weblog.jamisbuck.org/2010/12/27/maze-generation-recursive-backtracking) | Explains carving only to unvisited neighbors, then backtracking. | We apply that principle with an explicit stack on a wrapped, gated strip. Projection and wall/answer checks are separate. |

These comparisons reflect the pages' documented capabilities. They do not establish that another tool cannot reproduce the result with manual editing.
