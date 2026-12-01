Registered scope: Epoch Ladder, 20261201-2cf221aeab-P05. The material below preserves proposal history.

# P05 · Epoch Ladder — explain package selection offline

Owner /root/p05. Practical CLI. Prospective title following pre-registration conflict with another PO project. Research 2026-12-01 UTC. Searched all checked-out coordination records for Debian, apt, dpkg, deb822, pin semantics and Chinese equivalents: no matching package resolver.

**Observed need.** APT's preferences manual documents mixing repositories, source priorities, downgrade exceptions and highest-version tie breaking. dpkg status contains installed versions. Auditing a change in archive priorities is a release engineer's real workflow. We infer offline comparison against snapshots and per-candidate rejection reasons would make release changes easier to check; there is no claim of measured productivity. Inputs: status file, one or more Packages indexes tagged with explicit precomputed integer priority and source label. Output: decisions for installed/new/retained/upgrade/downgrade packages, candidate trace, stable machine-readable export, optional downgrade gate. No machine modification.

**Three references actually read.**
- Debian APT, apt_preferences.5.xml blob ec2a9c5310bacd31f0c0c08727709f21ab380ebb and apt-pkg/policy.cc ab21cd03971eb020d4bec7c11b7bcaa12fae90a9. The manual uses both 'exceeds 1000' and 'P >= 1000'; code compares priority < 1000 before forbidding a downgrade. Match actual code at 999, 1000, 1001, check using a synthetic apt-cache local-state harness. APT also handles dependency solving, release matching and policy records beyond scope. https://github.com/Debian/apt/blob/main/apt-pkg/policy.cc
- dpkg lib/dpkg/version.c blob f29c520fa54d8b371fbe24a5000b995c9936a812 implements epoch and segmented upstream/revision comparison. Use independent generated pair tests against installed dpkg 1.22.22. https://github.com/guillemj/dpkg/blob/main/lib/dpkg/version.c
- go-deb-version version.go blob d3849893c2fe0bf505854d627dedf6f56357d839 handles epoch parsing, last hyphen split and component validation. Use version strings with zeros, tildes, punctuation and equivalent encodings. https://github.com/knqyf263/go-deb-version/blob/master/version.go

**Acceptance.** Audit real local dpkg metadata plus reproducible synthetic archives. Check package plus architecture identity, status alternatives, multiple occurrences of one version, installed-only fallback, zero/negative archive priority, tie breaking by Debian version and reproducible output across index order. Document how architecture-all is represented and any divergence from APT. Reject corrupt metadata with paragraph/source context. Validate against dpkg and apt-cache policy in an isolated fixture, including behavior at threshold 1000. Hard parts: nonlexical version order, pin policy and candidate provenance, malformed/partial dpkg inputs. Does not install packages or fetch network data. Value is an explainable, reproducible simulation. Conditions: Python, dpkg, and apt-cache available locally.

## Earlier proposals retained for traceability (PO candidate conflicted before registration)

# P05 · Catalog Gate — gettext release audit

Status coordination_pending. Prospective owner /root/p05. Practical CLI. Research date 2026-12-01 UTC.

## Observed need and inference

Django's production compilemessages command passes --check-format to GNU msgfmt, and only adds fuzzy inclusion on request. Its translation guide explicitly describes why fuzzy entries are skipped by default, why named placeholders permit reordering, and how plural forms complicate substitution. The observed workflow is compiling translator-edited PO files into deployable catalogs. A localization release engineer needs to know what translated messages actually ship and where a formatting defect may surface. A deterministic catalog report and before/after regression gate would improve triage; that is our design inference, not a measured claim about translator time.

## Actual comparisons

- Django compilemessages source (blob 93cbc3e5f7e581b16eb7354dd0c27c4528291cb8) and translation guide (db800ebf8e2b106be7d493d053235edd7cc62b3e), read via GitHub. Match the default exclusion of fuzzy messages, preserve their visibility in release counts, and support context and named parameters. Django also produces MO artifacts; this tool focuses on pre-release diagnosis. https://github.com/django/django/blob/main/django/core/management/commands/compilemessages.py and https://github.com/django/django/blob/main/docs/topics/i18n/translation.txt
- Babel message checkers source (cf0fbcd3949e761866c96ff4c3c7e007d9298635). Read the plural cardinality check, percent-format positional and named compatibility checks and diagnostics. Use these as differential examples and distinguish structural problems from release-policy thresholds. https://github.com/python-babel/babel/blob/master/babel/messages/checkers.py
- polib source (7153db66bac857f43b9440b0310e0ea760bedaf9). Read translated/untranslated/fuzzy/obsolete filtering and percentage calculation. Keep obsolete history separate from the live denominator. Validate multilines and msgctxt against established parsing semantics. https://github.com/izimobil/polib/blob/master/polib.py

## Scope and test contract

Input a UTF-8 PO catalog and optionally its previous release. Parse multiline strings, escaped text, comments, flags, contexts, indexed plural forms and obsolete entries. Use header nplurals to check contiguous indexes. Assess named and positional Python %-format in flagged messages. Record unsupported dialects as unchecked. Produce human and JSON diagnostics with stable issue identity, source positions, distinct inventory states and separate exit codes for policy failure and operational errors. Compare issues by context/message/plural identity across line movement. Support paths with spaces, invalid encodings, duplicate keys, malformed quoting, and a fully obsolete catalog. No execution of plural expressions. Goal: identify newly introduced release defects even in debt-heavy catalogs, demonstrated using a real small upstream sample or licensed extract plus a deliberately mutated before/after fixture. Include a reproducible run and an independent reviewer. Hard parts are parser fidelity and avoiding misleading missing/extra placeholder claims when target plural rules differ. Verify against library semantics at V0; first focus on flagged Python-format, document exact subset and flag coverage explicitly.

## Independent alternate

Beat Map Joiner, a creative MIDI editing CLI: merge competing tempo tracks into a piecewise absolute-time axis, export remapped note events and a tempo-change audit. The hard problems are integer tick rounding and deterministic ordering of simultaneous events; verify equivalent real-time note boundaries across tempo discontinuities. Input/output are MIDI tempo and event streams. Musical value is preserving performed timing when combining tracks. Requires MIDI fixtures and an independent decoder. Distinct from message-catalog diagnostics.
