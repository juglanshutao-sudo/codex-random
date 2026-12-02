#!/usr/bin/env python3
"""Record an already verified main payload; never publish or invent a commit.

Run from the checkout that will receive the bookkeeping changes:

  python3 _lab/batches/20261202-d5305138/finalize_delivery.py \
    --payload-commit FULL_MAIN_PAYLOAD_COMMIT --payload-tree FULL_ROOT_TREE \
    --readback _lab/batches/20261202-d5305138/delivery/main-payload-readback.json \
    --audit-report _lab/batches/20261202-d5305138/release-audit/FINAL.json \
    --audit-sha256 SHA256_OF_THAT_ORIGINAL_AUDITOR_REPORT

All five arguments are required. --check-only performs validation without any
file writes or gallery execution. --main-ref defaults to refs/remotes/origin/main.
No network operation, git mutation, catalog mutation, or registry update occurs.
This is a one-time transition: existing delivered metadata is refused, not reset.

Implementation plan / proof contract
------------------------------------
1. Read the supplied proof bytes; validate objects, chronology, all 16 project
   payloads and their 24 original reviews before preparing a write.
2. Build the new metadata, state and final Markdown sections in memory. Invoke
   the existing, payload-bound build_gallery.py in a disposable staging tree.
3. Recheck proof and output inputs, then replace only the allowlisted files.
   Ordinary exceptions trigger rollback. This is NOT a multi-file transaction
   against SIGKILL, machine failure or power loss; do not run concurrent writers.

Readback JSON: schema="lab-main-readback-v1", batch_id, repository, branch="main",
payload_commit, payload_tree, observed_ref_commit, checked_at_utc, nonempty method,
verified=true, recursive_ls_tree_sha256. That digest means SHA-256 of EXACT
`git ls-tree -r -z <payload_commit>` stdout, not the later observed main tree.
Observed main and the current local remote-tracking main may be descendants of
the payload: both must contain it and preserve its 16 project subtrees and all
already-existing batch files. Additional batch evidence files are permitted.

Original auditor JSON: schema="lab-final-delivery-audit-v1", batch_id,
auditor="/root/release_audit", implementation_participation=false, verdict="pass",
payload_commit, payload_tree, readback_receipt_sha256, checked_at_utc,
project_count=16, final_review_reports=24, open_critical_important=[].
The explicit --audit-sha256 binds the whole original report. Preintegration
passes are not accepted. Both proof files must already exist inside this batch;
they need not be inside the earlier payload commit (no self-reference).

Writes: the 16 registered project.json files and this batch's state.json,
progress.md, release-notes.md and gallery.md. The payload proof goes into
delivery.main_commit/payload_commit; bookkeeping_commit stays null. Historical
author/reviewer records are retained. After this command the root agent must
rebuild the existing global catalog, publish the bookkeeping normally, read it
back, and update shared registration. This script does not assert those later
events. The gallery's historical PREFLIGHT link is not changed by this helper.
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import datetime as dt
import fcntl
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tempfile


BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]
BATCH_ID = "20261202-d5305138"
BATCH_REL = f"_lab/batches/{BATCH_ID}"
REPOSITORY = "juglanshutao-sudo/codex-random"
PROJECTS = (
    "bridge-ratio", "sqrt-observer", "constraint-rig", "singularity-route",
    "asset-turn", "roster-repair", "plate-layout", "wrench-fixture",
    "window-courier", "borrow-lens", "boundary-vault", "history-witness",
    "shutterwatch", "pinjoint-score", "interlock-forge", "vorticity-triptych",
)
PATHS = {f"P{n:02}": f"{name}--d5305138--p{n:02}" for n, name in enumerate(PROJECTS, 1)}
IMPORTANT_IDS = {"P08-OPS-V3-001", "P11-SYS-001", "P12-SYS-001",
                 "P14-CR-001", "P14-CR-002", "P16-CR-001"}
BOOKKEEPING = {"project.json", "docs/owner-report.md", "docs/iterations.md"}
OUTPUTS = {f"{p}/project.json" for p in PATHS.values()} | {
    f"{BATCH_REL}/{name}" for name in ("state.json", "progress.md", "release-notes.md", "gallery.md")}
ENV = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_NO_REPLACE_OBJECTS="1")
UTC = dt.timezone.utc
USER_ZONE = dt.timezone(dt.timedelta(hours=8), "Asia/Shanghai")


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def parse_json(data: bytes, label: str) -> dict | list:
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, f"Duplicate JSON key in {label}: {key}")
            result[key] = value
        return result
    def invalid_constant(value):
        raise ValueError(f"Non-JSON number in {label}: {value}")
    return json.loads(data, object_pairs_hook=pairs, parse_constant=invalid_constant)


def digest(value: str, length: int, label: str) -> str:
    require(isinstance(value, str) and re.fullmatch(f"[0-9a-f]{{{length}}}", value) is not None,
            f"{label} must be a full lowercase {length}-hex digest")
    return value


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT, env=ENV, stderr=subprocess.PIPE)


def oid(spec: str, kind: str) -> str:
    result = git("rev-parse", "--verify", f"{spec}^{{{kind}}}").decode().strip()
    return digest(result, 40, kind)


def safe_path(relative: str, *, leaf_symlink: bool = False) -> Path:
    parts = PurePosixPath(relative).parts
    require(parts and not PurePosixPath(relative).is_absolute() and
            all(p not in (".", "..") for p in parts) and "\\" not in relative,
            f"Unsafe repository path: {relative}")
    target = ROOT.joinpath(*parts)
    for part in (target, *target.parents):
        if part == ROOT:
            break
        require(not part.is_symlink() or (part == target and leaf_symlink),
                f"Symlink not allowed here: {part}")
    return target


def proof_path(argument: str) -> tuple[str, Path]:
    candidate = Path(argument)
    candidate = candidate if candidate.is_absolute() else ROOT / candidate
    relative = candidate.relative_to(ROOT).as_posix()
    target = safe_path(relative)
    require(relative.startswith(BATCH_REL + "/") and relative not in OUTPUTS,
            "Proof must be a durable file inside this batch, separate from all outputs")
    require(target.is_file(), f"Missing proof file: {relative}")
    return relative, target


def timestamp(value: str, label: str) -> dt.datetime:
    require(isinstance(value, str), f"Missing timestamp: {label}")
    parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(parsed.tzinfo is not None, f"Timezone required: {label}")
    return parsed.astimezone(UTC)


def tree_listing(commit: str) -> tuple[bytes, dict[str, tuple[str, str, str]]]:
    raw = git("ls-tree", "-r", "-z", commit)
    entries = {}
    for item in raw.split(b"\0"):
        if not item:
            continue
        header, path = item.split(b"\t", 1)
        name = path.decode("utf-8")
        require(name not in entries, f"Duplicate Git tree path: {name}")
        entries[name] = tuple(header.decode().split())
    return raw, entries


class Blobs:
    """One read-only cat-file process; large artifacts are not cached."""
    def __enter__(self):
        self.process = subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT,
                                        env=ENV, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        return self

    def read(self, object_id: str) -> bytes:
        digest(object_id, 40, "blob")
        self.process.stdin.write((object_id + "\n").encode())
        self.process.stdin.flush()
        header = self.process.stdout.readline().decode().strip().split()
        require(len(header) == 3 and header[:2] == [object_id, "blob"], f"Missing blob: {object_id}")
        count = int(header[2])
        data = self.process.stdout.read(count)
        require(len(data) == count and self.process.stdout.read(1) == b"\n", "Truncated Git blob")
        return data

    def __exit__(self, exc_type, exc, traceback):
        self.process.stdin.close()
        self.process.stdout.close()
        code = self.process.wait(timeout=10)
        if exc_type is None:
            require(code == 0, "git cat-file failed")


def identity(report: dict) -> str:
    who = report.get("reviewer")
    return who.get("identity") if isinstance(who, dict) else who


def expected_reports(slot: str) -> list[str]:
    number = int(slot[1:])
    if number <= 4:
        return [f"docs/reviews/research-{role}-v3.json" for role in "abc"]
    role = "ops" if number <= 8 else "systems" if number <= 12 else "creative"
    return [f"docs/reviews/{role}-v3.json"]


def validate(args):
    commit = digest(args.payload_commit, 40, "payload commit")
    root_tree = digest(args.payload_tree, 40, "payload tree")
    require(oid(commit, "commit") == commit and oid(commit, "tree") == root_tree,
            "Payload commit/tree object mismatch")
    digest(args.audit_sha256, 64, "original audit SHA-256")
    receipt_rel, receipt_path = proof_path(args.readback)
    audit_rel, audit_path = proof_path(args.audit_report)
    require(receipt_path != audit_path, "Receipt and independent audit must be separate files")
    proof_raw = {receipt_rel: receipt_path.read_bytes(), audit_rel: audit_path.read_bytes()}
    receipt = parse_json(proof_raw[receipt_rel], receipt_rel)
    audit = parse_json(proof_raw[audit_rel], audit_rel)
    require(sha(proof_raw[audit_rel]) == args.audit_sha256, "Original auditor report SHA mismatch")
    for document, schema in ((receipt, "lab-main-readback-v1"), (audit, "lab-final-delivery-audit-v1")):
        require(document.get("schema") == schema and document.get("batch_id") == BATCH_ID,
                f"Wrong proof schema or batch: {schema}")
        require(document.get("payload_commit") == commit and document.get("payload_tree") == root_tree,
                f"Proof does not bind this exact payload: {schema}")
    require(receipt.get("repository") == REPOSITORY and receipt.get("branch") == "main" and
            receipt.get("verified") is True and isinstance(receipt.get("method"), str) and
            bool(receipt["method"].strip()), "Receipt is not a verified main readback")
    require(audit.get("auditor") == "/root/release_audit" and
            audit.get("implementation_participation") is False and audit.get("verdict") == "pass",
            "A final PASS by the original independent delivery auditor is required")
    require(audit.get("readback_receipt_sha256") == sha(proof_raw[receipt_rel]),
            "Auditor did not sign this exact readback receipt")
    require(audit.get("project_count") == 16 and audit.get("final_review_reports") == 24 and
            audit.get("open_critical_important") == [], "Final audit counts or blocker gate failed")
    read_at = timestamp(receipt.get("checked_at_utc"), "readback")
    audit_at = timestamp(audit.get("checked_at_utc"), "audit")
    require(read_at <= audit_at <= dt.datetime.now(UTC) + dt.timedelta(minutes=5),
            "Audit must follow actual readback and must not be future-dated")
    require(re.fullmatch(r"refs/remotes/[A-Za-z0-9._-]+/main", args.main_ref) is not None,
            "--main-ref must name a remote-tracking main ref")
    observed = digest(receipt.get("observed_ref_commit"), 40, "observed main commit")
    current_main = oid(args.main_ref, "commit")
    raw_tree, entries = tree_listing(commit)
    require(receipt.get("recursive_ls_tree_sha256") == sha(raw_tree),
            "Receipt digest must match exact payload git ls-tree -r -z bytes")
    payload_batch = {p: row for p, row in entries.items() if p.startswith(BATCH_REL + "/")}
    for main_commit in set((observed, current_main)):
        require(oid(main_commit, "commit") == main_commit, "Missing observed main commit object")
        result = subprocess.run(["git", "merge-base", "--is-ancestor", commit, main_commit],
                                cwd=ROOT, env=ENV, capture_output=True)
        require(result.returncode == 0, "Observed/current main does not contain the payload")
        for directory in PATHS.values():
            require(git("rev-parse", f"{main_commit}:{directory}") == git("rev-parse", f"{commit}:{directory}"),
                    f"Later main changed this batch's project tree: {directory}")
        if main_commit != commit:
            _, later = tree_listing(main_commit)
            require(all(later.get(p) == row for p, row in payload_batch.items()),
                    "Later main changed an existing batch payload file")

    initial = {}
    selected_rel = f"{BATCH_REL}/selected.json"
    builder_rel = f"{BATCH_REL}/build_gallery.py"
    projects = []
    important = set()
    review_count = 0
    total_source_bytes = 0
    with Blobs() as blobs:
        def payload_file(path):
            require(path in entries and entries[path][1] == "blob", f"Missing payload file: {path}")
            return blobs.read(entries[path][2])
        selected_raw = payload_file(selected_rel)
        require(safe_path(selected_rel).read_bytes() == selected_raw, "Selected registry differs from payload")
        selected = parse_json(selected_raw, selected_rel)
        require(len(selected) == 16 and {row["slot"]: row["path"] for row in selected} == PATHS,
                "Selected projects are not exactly this batch's 16 owned paths")
        require(len({row["owner"] for row in selected}) == 16 and
                sum(row.get("research") is True for row in selected) == 4,
                "Owner or research quota identity mismatch")
        for row in selected:
            slot, directory = row["slot"], row["path"]
            require(row["owner"] == f"/root/p{int(slot[1:]):02}", f"Wrong original owner: {slot}")
            source_rows = []
            for path, (mode, kind, object_id) in sorted(entries.items()):
                if not path.startswith(directory + "/"):
                    continue
                require(kind == "blob" and mode in ("100644", "100755", "120000"),
                        f"Unsupported project entry: {path}")
                data = blobs.read(object_id)
                target = safe_path(path, leaf_symlink=mode == "120000")
                if mode == "120000":
                    require(target.is_symlink(), f"Expected payload symlink: {path}")
                    local = os.readlink(os.fsencode(target))
                else:
                    require(target.is_file() and not target.is_symlink(), f"Missing regular file: {path}")
                    local = target.read_bytes()
                    require(bool(target.stat().st_mode & 0o111) == (mode == "100755"),
                            f"Executable mode differs from payload: {path}")
                require(len(local) == len(data) and sha(local) == sha(data),
                        f"Working file differs from audited main payload: {path}")
                relative = path[len(directory) + 1:]
                if relative not in BOOKKEEPING and not relative.startswith("docs/reviews/"):
                    source_rows.append({"path": relative, "mode": mode, "sha256": sha(data), "bytes": len(data)})
            canonical = sha(json.dumps(source_rows, sort_keys=True, ensure_ascii=False,
                                       separators=(",", ":")).encode())
            total_source_bytes += sum(item["bytes"] for item in source_rows)
            meta_rel = directory + "/project.json"
            initial[meta_rel] = payload_file(meta_rel)
            meta = parse_json(initial[meta_rel], meta_rel)
            require(meta.get("batch_id") == BATCH_ID and meta.get("project_id") == f"{BATCH_ID}-{slot}",
                    f"Wrong project metadata identity: {slot}")
            require(meta.get("status") == "reviewed_pending_integration" and
                    meta.get("review_status") == "pass" and meta.get("delivery", {}).get("delivered") is False,
                    f"Expected undelivered final-review metadata; refusing repeated/partial transition: {slot}")
            require(meta.get("source_binding", {}).get("canonical_sha256") == canonical,
                    f"Production canonical mismatch: {slot}")
            records = meta.get("current_review", {}).get("reports", [])
            wanted = expected_reports(slot)
            require(len(records) == len(wanted) and {x["report"] for x in records} == set(wanted),
                    f"Wrong final review set: {slot}")
            reviewers = set()
            for record in records:
                raw = payload_file(directory + "/" + record["report"])
                report = parse_json(raw, record["report"])
                reviewer = identity(report)
                participation = report.get("implementation_participation")
                if participation is None and isinstance(report.get("reviewer"), dict):
                    participation = report["reviewer"].get("implementation_participation")
                require(participation is False and isinstance(reviewer, str) and reviewer != row["owner"],
                        f"Missing independent implementation declaration: {slot}")
                require(record.get("report_sha256") == sha(raw) and record.get("reviewer") == reviewer and
                        report.get("verdict") == record.get("verdict") == "pass" and
                        report.get("reviewed_source_sha256") == record.get("canonical_source_sha256") == canonical,
                        f"Final review SHA/identity/verdict/canonical mismatch: {slot}")
                require(record.get("reviewed_commit") == report.get("reviewed_commit") and
                        record.get("reviewed_project_tree") == report.get("reviewed_tree", report.get("reviewed_project_tree")),
                        f"Review commit/tree binding mismatch: {slot}")
                digest(report["reviewed_commit"], 40, "reviewed commit")
                reviewers.add(reviewer)
                for finding in report.get("findings", []):
                    severity = finding.get("severity", "").lower()
                    if severity in ("critical", "important"):
                        require(finding.get("status") == "closed", f"Open blocker: {slot} {finding}")
                    if severity == "important":
                        important.add(finding.get("id", finding.get("finding_id")))
                review_count += 1
            require(len(reviewers) == len(wanted), f"Repeated reviewer identity: {slot}")
            projects.append((row, meta, canonical, len(source_rows),
                             git("rev-parse", f"{commit}:{directory}").decode().strip()))
        require(review_count == 24 and important == IMPORTANT_IDS, "Expected 24 final reviews and six closed Important findings")
        for name in ("state.json", "progress.md", "release-notes.md", "gallery.md", "build_gallery.py"):
            path = f"{BATCH_REL}/{name}"
            initial[path] = payload_file(path)
            require(safe_path(path).read_bytes() == initial[path], f"Mutable input changed since payload: {path}")
        state = parse_json(initial[f"{BATCH_REL}/state.json"], "state.json")
        require(state.get("batch_id") == BATCH_ID and state.get("completed_projects") == 0 and
                state.get("final_reviews_passed") == 16 and state.get("final_review_reports") == 24,
                "State must contain 16/24 reviews and zero prior deliveries")
        require(len(state.get("slots", [])) == 16 and
                {s["slot"]: s["path"] for s in state["slots"]} == PATHS, "State slots mismatch")
    return dict(commit=commit, root_tree=root_tree, observed=observed, current_main=current_main,
                receipt=receipt, audit=audit, receipt_rel=receipt_rel, audit_rel=audit_rel,
                proof_raw=proof_raw, initial=initial, selected=selected, selected_raw=selected_raw,
                projects=projects, state=state, source_bytes=total_source_bytes, builder_rel=builder_rel)


def final_markdown(original: bytes, heading: str, proof: dict, now: dt.datetime) -> bytes:
    text = original.decode()
    require("<!-- lab-final-delivery -->" not in text, "Final Markdown section already exists")
    lines = text.splitlines()
    title = lines[0] if lines and lines[0].startswith("# ") else heading
    historical = "\n".join(lines[1:] if title == lines[0] else lines).strip()
    historical = re.sub(r"^(#{1,5}) ", r"\1# ", historical, flags=re.M)
    receipt_link = PurePosixPath(proof["receipt_rel"]).relative_to(BATCH_REL).as_posix()
    audit_link = PurePosixPath(proof["audit_rel"]).relative_to(BATCH_REL).as_posix()
    section = f"""{title}

<!-- lab-final-delivery -->
## 最终交付记录

**16/16 项的完整成果载荷已进入 main 并真实回读；24/24 份最终领域评审通过，六个 Important 均已由原评审员复验关闭。原交付审计员已对该主分支载荷签署最终 pass。**

记录时间：{now.astimezone(USER_ZONE).isoformat()}（Asia/Shanghai）。

| 证明 | 固定值 |
| --- | --- |
| main 上的成果载荷 commit | `{proof['commit']}` |
| 成果载荷根 tree | `{proof['root_tree']}` |
| 实际回读时 main commit | `{proof['observed']}` |
| [原始回读凭据]({receipt_link}) SHA-256 | `{sha(proof['proof_raw'][proof['receipt_rel']])}` |
| [原交付审计]({audit_link}) SHA-256 | `{sha(proof['proof_raw'][proof['audit_rel']])}` |

以上 commit 证明已发布的源码、成品、原始数据与最终领域报告。本段及随后生成的状态/目录是后续交付记账；其未来保存 commit 未在此预填。其他团队在 main 上的后续正常推进，不改变该固定载荷及已核实的本批内容。共同登记与全局目录的后续保存仍由主智能体实际执行并回读。

## 交付前记录（保留历史）

下面保留交付前快照及当时的 0/16 或待回读表述；当前交付事实以本页上方的固定证明为准。

{historical}
"""
    return section.encode()


def prepare(proof: dict, now: dt.datetime) -> dict[str, bytes]:
    common = {"verified": True, "payload_commit": proof["commit"], "payload_tree": proof["root_tree"],
              "main_commit": proof["commit"], "observed_ref_commit": proof["observed"],
              "checked_local_main_commit": proof["current_main"], "branch": "main",
              "readback_receipt": proof["receipt_rel"],
              "readback_receipt_sha256": sha(proof["proof_raw"][proof["receipt_rel"]]),
              "audit_report": proof["audit_rel"], "audit_report_sha256": sha(proof["proof_raw"][proof["audit_rel"]]),
              "verified_at_utc": proof["receipt"]["checked_at_utc"],
              "audited_at_utc": proof["audit"]["checked_at_utc"], "recorded_at_utc": now.isoformat(),
              "path_base": "repository", "bookkeeping_commit": None,
              "bookkeeping_publication": "not asserted by this record; subsequent root publication and readback required"}
    outputs = {}
    state = copy.deepcopy(proof["state"])
    slots = {item["slot"]: item for item in state["slots"]}
    for row, original, canonical, count, tree in proof["projects"]:
        meta = copy.deepcopy(original)
        delivered = dict(common, status="delivered", delivered=True, project_tree=tree,
                         canonical_sha256=canonical, canonical_file_count=count)
        meta.update(status="delivered", delivery=delivered, metadata_updated_utc=now.isoformat())
        meta["delivery"]["remote_readback"] = {
            "receipt": proof["receipt_rel"], "sha256": common["readback_receipt_sha256"],
            "payload_commit": proof["commit"], "payload_tree": proof["root_tree"], "verified": True}
        meta["source_binding"]["final_remote_equivalence"] = {
            "verified": True, "payload_commit": proof["commit"], "project_tree": tree,
            "canonical_sha256": canonical, "receipt": proof["receipt_rel"], "audit_report": proof["audit_rel"]}
        for field in ("verification", "validation"):
            if isinstance(meta.get(field), dict) and "independent_review" in meta[field]:
                meta[field]["independent_review"] = "V3 final pass; bound payload independently audited and verified on main"
        outputs[row["path"] + "/project.json"] = json_bytes(meta)
        slots[row["slot"]].update(stage="delivered", remote_delivery=copy.deepcopy(delivered))
    state.setdefault("checkpoint_scope_before_delivery", state.get("checkpoint_scope"))
    state.update(completed_projects=16, final_reviews_passed=16, final_review_reports=24,
                 expected_final_review_reports=24, remote_delivery=dict(common, verified_projects=16),
                 checkpoint_scope="All 16 production payloads and 24 final field reviews independently audited and read back on main; later bookkeeping publication is separately recorded.",
                 snapshot_utc=now.isoformat(), snapshot_user_timezone=now.astimezone(USER_ZONE).isoformat())
    outputs[f"{BATCH_REL}/state.json"] = json_bytes(state)
    for name in ("progress.md", "release-notes.md"):
        relative = f"{BATCH_REL}/{name}"
        outputs[relative] = final_markdown(proof["initial"][relative], f"# {BATCH_ID}", proof, now)
    return outputs


def stage_gallery(proof: dict, outputs: dict[str, bytes]) -> bytes:
    """Execute the existing builder with staged metadata and read-only data links."""
    builder = safe_path(proof["builder_rel"])
    require(builder.read_bytes() == proof["initial"][proof["builder_rel"]], "Gallery builder changed")
    with tempfile.TemporaryDirectory(prefix=".delivery-stage-", dir=BATCH) as directory:
        stage = Path(directory)
        stage_batch = stage / BATCH_REL
        stage_batch.mkdir(parents=True)
        (stage_batch / "selected.json").write_bytes(proof["selected_raw"])
        (stage_batch / "state.json").write_bytes(outputs[f"{BATCH_REL}/state.json"])
        for row in proof["selected"]:
            destination = stage / row["path"]
            destination.mkdir()
            for source in safe_path(row["path"]).iterdir():
                if source.name != "project.json":
                    (destination / source.name).symlink_to(source, target_is_directory=source.is_dir())
            (destination / "project.json").write_bytes(outputs[row["path"] + "/project.json"])
        spec = importlib.util.spec_from_file_location("lab_delivery_gallery", builder)
        module = importlib.util.module_from_spec(spec)
        previous = sys.dont_write_bytecode
        sys.dont_write_bytecode = True
        try:
            spec.loader.exec_module(module)
            module.ROOT, module.BATCH = stage, stage_batch
            with contextlib.redirect_stdout(io.StringIO()) as capture:
                module.main()
            result = parse_json(capture.getvalue().encode(), "gallery stdout")
            require(result.get("projects") == result.get("final_review_passes") == result.get("delivered") == 16,
                    "Existing gallery did not render 16/16 verified deliveries")
            return (stage_batch / "gallery.md").read_bytes()
        finally:
            sys.dont_write_bytecode = previous


def atomic_write(path: Path, data: bytes, mode: int) -> None:
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(prefix=".delivery-write-", dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def publish(proof: dict, outputs: dict[str, bytes]) -> None:
    require(set(outputs) == OUTPUTS, "Unexpected output write set")
    for relative, before in {**proof["initial"], **proof["proof_raw"]}.items():
        require(safe_path(relative).read_bytes() == before, f"Input changed during validation: {relative}")
    require(safe_path(f"{BATCH_REL}/selected.json").read_bytes() == proof["selected_raw"], "Selected registry changed")
    require(oid(proof["main_ref"], "commit") == proof["current_main"],
            "Tracking main advanced during this run; rerun validation against the new main")
    modes = {relative: stat.S_IMODE(safe_path(relative).stat().st_mode) for relative in outputs}
    written = []
    try:
        for relative in sorted(outputs):
            written.append(relative)
            atomic_write(safe_path(relative), outputs[relative], modes[relative])
    except BaseException:
        failures = []
        for relative in reversed(written):
            try:
                atomic_write(safe_path(relative), proof["initial"][relative], modes[relative])
            except BaseException as error:
                failures.append(f"{relative}: {error}")
        if failures:
            raise RuntimeError("Rollback incomplete; inspect these owned files: " + "; ".join(failures))
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--payload-commit", required=True)
    parser.add_argument("--payload-tree", required=True)
    parser.add_argument("--readback", required=True)
    parser.add_argument("--audit-report", required=True)
    parser.add_argument("--audit-sha256", required=True)
    parser.add_argument("--main-ref", default="refs/remotes/origin/main")
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    require(ROOT == Path(git("rev-parse", "--show-toplevel").decode().strip()).resolve(), "Wrong checkout root")
    require(BATCH.name == BATCH_ID, "Wrong batch location")
    with Path(__file__).open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        proof = validate(args)
        proof["main_ref"] = args.main_ref
        summary = {"batch_id": BATCH_ID, "payload_commit": proof["commit"], "payload_tree": proof["root_tree"],
                   "projects": 16, "final_reviews": 24, "closed_important": 6,
                   "canonical_source_bytes": proof["source_bytes"], "writes_applied": False}
        if not args.check_only:
            outputs = prepare(proof, dt.datetime.now(UTC))
            outputs[f"{BATCH_REL}/gallery.md"] = stage_gallery(proof, outputs)
            publish(proof, outputs)
            summary.update(writes_applied=True, files=sorted(outputs), bookkeeping_commit=None)
        summary["remaining_root_actions"] = [
            "Rebuild the existing global catalog because project.json source hashes and status changed.",
            "Consider pointing gallery's historical audit link to the original auditor's final report.",
            "Publish bookkeeping normally, read it back, and update shared registration with the real result."]
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, subprocess.SubprocessError, RuntimeError, KeyError, TypeError) as error:
        print(f"Delivery finalization refused: {error}", file=sys.stderr)
        raise SystemExit(2)
