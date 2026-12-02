# Historical owner snapshots

The existing `source-manifest.json`, `delivery-manifest.json` and `render-manifest.json` in this directory belong to the V1.0.1 author freeze. Their original bytes are retained. They are historical content lists, not a claim that current V3 source or mutable owner/project/review records still match those bytes.

Current V3 source and fixed outputs use `../v3/source-manifest.json` and `../v3/artifact-manifest.json`. Their inputs exclude project status, owner reports, iteration logs, reviews, runtime command logs and generated manifests. The real mutation check is `../v3/evidence/manifest-independence.json`. Root's final Git tree binds the complete final delivery, including all mutable bookkeeping, without self-referential file lists.
