# Epoch Ladder

Audit which Debian package versions a set of release priorities would select. Give each archive a label and an already-resolved integer priority. The report traces every available candidate back to its source and paragraph line, including candidates that the downgrade safeguard rejects. Runs offline with Python 3.9+ and the standard library.

## Compare two release snapshots

From this directory:

```sh
./epoch_ladder.py --status examples/status \
  --source stable 1000 examples/stable --source testing 500 examples/testing --explain
```

Look at clockwork. The installed version is 2.0-2. Stable supplies 2.0-1 and testing supplies 2.0-3. At priority 1000 the older stable release wins. Change 1000 to 999 and testing wins because the older candidate is now ineligible. The examples are original synthetic catalog records. To inspect your machine without changing it:

```sh
./epoch_ladder.py --status /var/lib/dpkg/status --json > installed.json
```

Supply deb822 Packages files as plain UTF-8, .gz or .xz. Pristine status snapshots can use the same encodings. Redirect JSON to save or compare results. Repeated source labels and malformed input exit 2 with an explanation on standard error. Successful runs return 0; --fail-downgrade returns 1 after printing its normal report when a selected candidate would downgrade a package. Text with --explain and JSON include source label, paragraph line, priority, version and rejection reason. JSON relative_to_installed is −1, 0, 1 or null for a new identity.

## Find exactly when a pin changes the result

Add `--sweep stable` to the first command. For each identity supplied by stable, the tool reports inclusive integer priority ranges with the same selected version, action and source. The report for clockwork changes from a testing upgrade to a stable downgrade precisely at 1000. For paper-fold the switch happens at 100 because its higher-epoch stable version wins a priority tie against the installed copy. Loom-core switches sources at 500 even though the two spellings are equivalent in Debian ordering. See the [reproducible sweep](evidence/sweep.json).

The sweep varies every offer from one archive together and keeps all other priorities fixed. Only eligibility thresholds 1 and 1000 and comparisons to the best fixed offer can change the winner; evaluating those boundaries and coalescing equal outcomes covers the entire signed 16-bit range. Each decision still reports its original configured winner. The downgrade gate uses that configured decision. With `--json`, each affected package includes `priority_ranges` and the report names the source in `sweep_source`.

## Interpretation

- Each Package and Architecture pair forms a separate identity. Architecture all remains a literal key. All fully installed records, including held packages, provide the current version and a fallback offer at priority 100. All three dpkg Status tokens are validated, case-insensitively, before lifecycle filtering. A valid state other than fully installed contributes no fallback offer.
- Discard candidates at nonpositive priority. For an older candidate require priority at least 1000. Among eligible offers use highest priority, then greatest Debian version. Debian orders epoch, upstream and Debian revision separately and treats a tilde as earlier than the end of the string. Zero-padded digit runs and missing revision vs revision zero can tie. Alphabetically first source then spelling and line break policy-equivalent ties for reproducible provenance.
- A retain, upgrade or downgrade describes candidate selection. Applying changes requires a separate dependency solver. This model assumes explicit index-wide priorities; it does not parse apt_preferences rules, model phasing or multiarch architecture transitions, respect holds as an installation action, or fetch or install anything. Multiple offers are retained even when their versions compare equal.
- Memory scales with candidate offers and the generated report. File parsing handles continued fields and case-insensitive field names. Only binary versions accepted by the documented Debian version grammar are supported.

## Reproduce the evidence

Run ./verify.sh on Debian with /usr/bin/apt-get, apt-cache, dpkg, Python 3.9+ and a readable /var/lib/dpkg/status. It makes a disposable local file archive, runs apt-get update against that archive in an isolated APT state directory, compares candidate selections to apt-cache policy and checks 350 deterministic version-order pairs against dpkg. Fourteen dpkg-query fixtures exercise valid and invalid Status tokens. Forty-five direct priority selections verify the reported sweep intervals. Tests also include CLI exit status, malformed and compressed input, archive ordering and the live installed snapshot. No remote mirror is required. [Recorded outputs](evidence/verification.json) and the [sample export](evidence/sample.json) are included.

See [design and actual reference sources](DESIGN.md) for the release-engineering workflow and comparison with Debian APT, dpkg and go-deb-version, and [development evidence](STAGES.md) for the verified stages. The implementation, tests and catalog fixtures were written for this project; source references are behavioural comparisons.
