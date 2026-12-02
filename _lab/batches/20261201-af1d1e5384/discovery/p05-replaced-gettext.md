# P05 · Locale Ledger (locale-ledger)

Demand-backed practical CLI for release engineers reviewing gettext catalogs. A translated C printf string can reorder valid arguments or accidentally shift the argument consumed by an asterisk. An offline local check should identify the specific slot, original and translated directive, PO field, context and physical line. Inputs: UTF-8 PO files carrying c-format / possible-c-format. Outputs: editor-friendly text or structured JSON, with usable examples and 0/1/2 exit statuses. Strict slot preservation, including plural forms; document this policy and every skipped category. Owner P05, isolated project directory locale-ledger.

Evidence and reference comparisons:
- GNU gettext's manual describes translator reordering, c-format flag selection and msgfmt static type/number checks in response to actual runtime failures. Our CLI provides inspectable slot contracts for reviewers and machine-readable output; it does not compile MO files. https://www.gnu.org/software/gettext/manual/gettext.html#c_002dformat-Flag
- Weblate checks flagged strings during translation and documents omitted placeholders and the plural single-count exception. Our CLI runs offline and conservatively reports strict plural slot changes, so it can differ on intentional omissions. https://docs.weblate.org/en/latest/user/checks.html#formatted-strings
- Translate Toolkit pofilter's printf test compares directive details, permitting positional reordering, and outputs translation units for corrections. Our comparator indexes argument roles, tolerates display-only flag/fixed-width edits, emits both directives with source locations, and can expose the full contract on a clean entry. https://docs.translatehouse.org/projects/translate-toolkit/en/latest/commands/pofilter_tests.html#printf

Technical challenges:
1. Sequential argument consumption orders dynamic width and precision ahead of the converted value; positional indicators bind all three independently. Detect mixed numbering, zero/gapped slots, typed reuse and role shifts such as exchanging integer width and precision. Do not interpret formatting directives at runtime.
2. Parse multiline / contextual / indexed plural PO fields and map logical format offsets through continuation lines and escapes. Skip fuzzy, obsolete, header, unflagged and untranslated entries transparently. Check source plural variants explicitly without assuming target index 0 means English singular.

Acceptance: CLI demonstrates safe indexed reordering and %% alongside a faulty star slot, type change, trailing missing slot, invalid syntax and non-first plural failure with exact directive evidence. JSON reports files plus summary. Include independently checkable valid/faulty fixtures and a generated equivalence set. Malformed input yields a controlled status. Python 3 standard library only.

Independent alternate: Tidal Window — a reproducible harmonics experiment to measure where a two-constituent tide prediction loses phase identification as a synthetic gauge record shortens. Compare to exact planted coefficients and a single-sinusoid baseline on withheld timestamps.

Observed project failure beyond tool documentation: David Shea's published translation-canary run records an Anaconda release-branch Russian catalog failing at line 621, where msgstr[2] and msgid_plural had different format counts and msgfmt refused to compile. The recorded output was visible on the author's public gist index. https://gist.github.com/dashea/c87959699bfca9a1b679d1cc22ae6960

V0 local glibc snprintf probe, fixed format literals only, arguments (8, 2, 3.125, "km"): sequential "%*.*f %s" returned "    3.12 km" (11 bytes), indexed "%4$s %3$*1$.*2$f" returned "km     3.12" (11), and indexed swapped width/precision "%4$s %3$*2$.*1$f" returned "km 3.12500000" (13). The third substitution demonstrates an observable error despite identical argument types and arity. User-provided inputs will only be parsed.
