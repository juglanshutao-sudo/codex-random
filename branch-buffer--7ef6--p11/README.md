# Branch Buffer · 分支文本缓冲区

An editor implementer can check out either side of a fork and translate a diagnostic's line and column to a scalar offset in that version. This Python 3.12 standard-library engine keeps every root accessible in memory. A UTF-8 JSON trace reproduces the session in a fresh process.

## Run the fork

From this directory, run:

```sh
python branch.py demo.json --save /tmp/branch-session.json --export /tmp/branch-dog.txt
python branch.py /tmp/branch-session.json --append reopen.json --export /tmp/branch-cat.txt
python verify.py
```

The first command starts with 猫😀 followed by LF, inserts an exclamation point on version 1, checks out version 0, then substitutes 犬 on version 2. Its graph reports both children of version 0. Position 3 in version 2 is line 1, column 0. The second command selects version 1 and exports 猫😀! followed by LF. Each output line contains a zero-based step, selected head and result. Reopening emits results for appended commands. Use `python branch.py --help` for file options.

Start another trace by changing the `initial` string and the `commands` array in demo.json. Each command is an object with `op` and the following exact fields.

| op | Fields | Result |
|---|---|---|
| edit | start, end, text | New sequential version ID. Replace [start,end), use equal bounds for insertion or empty text for deletion. Even an empty edit creates a version. |
| checkout | version | Selected ID, starting at 0. The next edit branches from this ID. |
| text | | Selected version's full string |
| graph | | All versions, parents, scalar sizes, lines, piece counts and heights |
| position | at | [line,column] |
| offset | line,column | Scalar offset |

All coordinates are zero based and count Unicode scalars. Combining marks each occupy a column. LF terminates a line, CR is ordinary text. An offset on LF names the preceding line's end. EOF is valid, including the sole position of an empty document and the empty final line after a trailing LF. Invalid indices, surrogates or malformed commands produce a nonzero exit. A failed command leaves prior save files intact. Writes to each destination use atomic replacement. Save and export are separate file operations.

## Inside an edit

A leaf stores a source reference, starting offset and length. Each immutable source indexes its LF offsets once. Internal AVL nodes sum scalar lengths, pieces and LF counts. Splitting uses subtree sizes, joining copies the taller spine and rotates to restore balance. The edit splits twice, discards the replaced range and joins around the insertion. Each root has a parent ID. Checkout changes one integer in O(1). Coordinate lookup descends O(log pieces) nodes and binary searches a source LF index. Materializing text is linear in output and pieces. The JSON archive rebuilds roots by replaying the trace on open.

## Evidence and boundaries

V0 examined a two-scalar prefix that occupies seven UTF-8 bytes. Built-in splitlines dropped the final empty line. See [probe and rejection condition](V0.md) and [raw output](evidence/v0.txt). V1 introduced immutable AVL spans and explicit LF indexing. Run `python verify.py` to reproduce [measurements](evidence/v1.txt). The seeded string oracle checks every offset in 1,801 retained versions, verifies each node's dimensions and balance, and exercises alternate parents. A sequence of 4,096 appends retained 8,178 of the prior root's 8,189 nodes by identity, reaching height 13. Per-character inserts still produced 4,096 pieces. Remaining costs include fragmentation, retaining discarded source text while older versions live, and archive replay. There is no pruning, merge, collaborative coordinate transform, or grapheme segmentation. Use graph to inspect growth.

## Need and references

Sources inspected 2026-12-02. The sample texts, traces, code and test generator were written for this project. External materials are linked as conceptual references. No external code, fixtures or illustrations are redistributed.

- Peng Lyu's 2018-03-23 report describes an editor's need for fast line-oriented operations and excessive overhead from per-line objects on a high-line-count file. This observation motivates measuring subtree and piece counts here. VS Code handles production line-ending cases beyond this engine's LF contract. [Text Buffer Reimplementation](https://code.visualstudio.com/blogs/2018/03/23/text-buffer-reimplementation)
- Charles Crowley describes immutable original storage, append-only additions, splitting spans and combining sequential inserts. This implementation indexes each inserted source separately and leaves adjacent inserts fragmented. The linked section carries no visible publication date. [The piece table method](https://www.cs.unm.edu/~crowley/papers/sds/node15.html)
- Vim 9.2's undo manual, revised 2026-02-14, documents selecting numbered changes and navigating alternate branches. This supplies an observed workflow for explicit version selection. Branch Buffer exposes parents and coordinate queries to developers, while Vim also supports time-oriented navigation and undo blocks. [Vim undo manual](https://vimhelp.org/undo.txt.html)
