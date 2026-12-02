# Sources and design choices

Consulted 2026-12-01. The following observations describe specific published interfaces and teaching materials. They establish precedent for the task and its teaching use. We collected no user survey or adoption measurements.

| Source | Observed mechanism and scope | Choice for Proof Loom |
| --- | --- | --- |
| [CMU 15-414, Lecture Notes on Sequent Calculus, classical rules and inversion](https://www.cs.cmu.edu/~15414/s24/lectures/12-sequents.pdf) | The multiple-conclusion classical formulation permits backward invertible steps. Three propositional rules branch. The lecture presents the rules to students, including the distinction between search and derivation. | Give each exported node a principal formula and ordered premises. Leave cut out of the grammar and replay the tree against a second implementation of the rules. A static rule sheet alone cannot check a student's saved tree. |
| [Wolfgang Schwarz, Tree Proof Generator, entering formulas and supported logics](https://www.umsu.de/trees/) | Accepts learner-entered statements and produces a semantic tableau or a countermodel in the browser. It also handles modal and first-order syntax. | Preserve the two-outcome workflow with a narrower classical propositional grammar and a local JSON interchange. Its documented output calculus is a semantic tableau. |
| [SymPy Logic, Inference and truth tables](https://docs.sympy.org/latest/modules/logic.html#inference) | The satisfiability API returns a satisfying assignment when one exists. Its documentation presents concrete assignments, and the logic module also supplies truth tables. | Falsifying the original goal corresponds to satisfying its negation. Check the reported assignment directly and compare bounded decisions against an independent four-world oracle. A satisfiability return value alone does not show how to derive a sequent. |

These are linked explanatory references. No third-party source code, figures, example files or proof trees are bundled. Examples, syntax code, proof search, rule encoding and tests were created here. Rule names and logic notation are conventional.
