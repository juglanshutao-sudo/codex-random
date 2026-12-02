/* ChatGPT functions.exec orchestration helpers. Evaluate this expression in that
   runtime; GitHub credentials stay inside the connector. Branch updates are leased.
   This is batch infrastructure, not a separately counted project. */
(function () {
  const root = "/workspace/scratch/d530513807aa";
  const repository = "juglanshutao-sudo/codex-random";

  async function readText(path, count) {
    if (!/^[A-Za-z0-9_./-]+$/.test(path) || !path.startsWith(root + "/")) throw Error("Unexpected local path");
    const parts = [];
    for (let start = 0; start < count; start += 300000) {
      const jobs = [];
      for (let offset = start; offset < Math.min(start + 300000, count); offset += 50000) {
        jobs.push(tools.exec_command({cmd: `python3 -c 'from pathlib import Path; print(Path("${path}").read_text()[${offset}:${offset + 50000}],end="")'`, shell: "bash", login: false, max_output_tokens: 40000}));
      }
      for (const result of await Promise.allSettled(jobs)) {
        if (result.status !== "fulfilled" || result.value.exit_code !== 0) throw Error("Local text read failed");
        parts.push(result.value.output);
      }
    }
    const text = parts.join("");
    // Python's slices/count use Unicode code points, not UTF-16 code units.
    let codepoints = 0;
    for (const _ of text) codepoints++;
    if (codepoints !== count) throw Error(`Text length mismatch ${codepoints}/${count}`);
    return text;
  }

  async function uploadOne(entry) {
    if (!/^[0-9a-f]{40}$/.test(entry.sha)) throw Error("Invalid blob SHA");
    if (entry.bytes > 11 * 1024 * 1024) throw Error("Blob needs lossless transport parts before upload: " + entry.path);
    const prep = await tools.exec_command({cmd: `python3 -c 'import base64,subprocess,pathlib; b=subprocess.check_output(["git","cat-file","blob","${entry.sha}"],cwd="${root}/codex-random"); p=base64.b64encode(b); pathlib.Path("${root}/upload-${entry.sha}.b64").write_bytes(p); print(len(p))'`, shell: "bash", login: false, max_output_tokens: 100});
    if (prep.exit_code !== 0) throw Error(prep.output);
    const length = Number(prep.output.trim()), chunks = [];
    for (let start = 0; start < length; start += 393216) {
      const jobs = [];
      for (let offset = start; offset < Math.min(start + 393216, length); offset += 32768) {
        jobs.push(tools.exec_command({cmd: `python3 -c 'with open("${root}/upload-${entry.sha}.b64","rb") as f: f.seek(${offset}); print(f.read(32768).decode(),end="")'`, shell: "bash", login: false, max_output_tokens: 40000}));
      }
      for (const result of await Promise.allSettled(jobs)) {
        if (result.status !== "fulfilled" || result.value.exit_code !== 0) throw Error("Blob chunk read failed");
        chunks.push(result.value.output);
      }
    }
    const content = chunks.join("");
    if (content.length !== length) throw Error("Base64 length mismatch");
    notify({upload_request: entry.path, bytes: entry.bytes, encoded_characters: length});
    const result = await tools.mcp__codex_apps__github_create_blob({repository_full_name: repository, content, encoding: "base64"});
    if (result.structuredContent?.sha !== entry.sha) throw Error("Blob SHA mismatch: " + JSON.stringify(result).slice(0, 700));
    const saved = await tools.exec_command({cmd: `python3 - <<'PY'\nimport json,fcntl\nfrom pathlib import Path\np=Path("${root}/codex-random/_lab/batches/20261202-d5305138/transfers/blob-receipts.json")\nwith p.with_suffix('.lock').open('a') as lock:\n fcntl.flock(lock,fcntl.LOCK_EX)\n d=json.loads(p.read_text());d['objects']=sorted(set(d['objects'])|{"${entry.sha}"});q=p.with_suffix('.tmp');q.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\\n');q.replace(p)\nPath("${root}/upload-${entry.sha}.b64").unlink(missing_ok=True)\nPY`, shell: "bash", login: false, max_output_tokens: 100});
    if (saved.exit_code !== 0) throw Error("Blob exists, but receipt persistence failed: " + saved.output);
    const done = load("active_uploaded") || {};
    done[entry.sha] = true;
    store("active_uploaded", done);
    notify({uploaded: entry.path, bytes: entry.bytes, verified_objects: Object.keys(done).length});
    return entry.sha;
  }

  async function publishProjection(path, count, label) {
    const transfer = JSON.parse(await readText(path, count));
    const attached = transfer.attached_entries || [];
    // Bound each request. Large monolithic tree calls previously outlived an
    // orchestration session; immutable intermediate trees are safe to retain.
    const groups = [];
    let group = [], characters = 0;
    for (const entry of [...transfer.entries, ...attached]) {
      const size = JSON.stringify(entry).length;
      if (group.length && characters + size > 600000) {
        groups.push(group); group = []; characters = 0;
      }
      group.push(entry); characters += size;
    }
    if (group.length) groups.push(group);
    let tree = transfer.base_tree;
    for (let i = 0; i < groups.length; i++) {
      const result = await tools.mcp__codex_apps__github_create_tree({repository_full_name: repository, base_tree_sha: tree, tree_elements: groups[i]});
      tree = result.structuredContent?.sha;
      if (!/^[0-9a-f]{40}$/.test(tree || "")) throw Error("Tree creation failed: " + JSON.stringify(result).slice(0, 700));
      const receipt = await tools.exec_command({cmd: `python3 -c 'import json;from pathlib import Path;Path("${root}/projection-receipt.json").write_text(json.dumps({"base_commit":"${transfer.base_commit}","target_commit":"${transfer.target_commit}","applied_groups":${i + 1},"total_groups":${groups.length},"tree":"${tree}"}))'`, shell: "bash", login: false, max_output_tokens: 100});
      if (receipt.exit_code !== 0) throw Error("Cannot persist intermediate tree receipt");
      notify({tree_group: i + 1, total_groups: groups.length, tree});
    }
    if (tree !== (transfer.uploaded_projection_tree || transfer.inline_tree)) throw Error("Projection tree mismatch: " + tree);
    const remaining = transfer.pending_blobs.length - attached.length;
    const commit = await tools.mcp__codex_apps__github_create_commit({repository_full_name: repository, parent_sha: transfer.base_commit, tree_sha: tree, message: label + "\n\nDevelopment checkpoint; " + remaining + " artifact paths in this delta remain pending. Local snapshot " + transfer.target_commit + "; expected snapshot tree " + transfer.target_tree + ". Inherited missing artifacts, if any, are tracked separately. This is not final delivery."});
    const sha = commit.structuredContent?.sha;
    if (!sha) throw Error("Commit creation failed: " + JSON.stringify(commit).slice(0, 700));
    const update = await tools.mcp__codex_apps__github_update_ref({repository_full_name: repository, branch_name: "lab/20261202-d5305138", sha, expected_sha: transfer.base_commit, force: false});
    if (update.structuredContent?.success !== true) throw Error("Conditional update rejected: " + JSON.stringify(update).slice(0, 1000));
    store("media_transfer", transfer);
    store("media_partial_tree", tree);
    store("media_partial_commit", sha);
    return {commit: sha, partial_tree: tree, remaining, target: transfer.target_commit};
  }

  async function attachUploaded(transferPath, label) {
    if (!/^[A-Za-z0-9_./-]+$/.test(transferPath) || !transferPath.startsWith(root + "/")) throw Error("Unexpected transfer path");
    const transfer = load("media_transfer");
    const uploaded = load("active_uploaded") || {};
    const attached = load("media_attached_paths") || Object.fromEntries((transfer.attached_entries || []).map(e => [e.path, true]));
    const additions = transfer.pending_blobs.filter(e => uploaded[e.sha] && !attached[e.path]);
    if (!additions.length) return {nothing_to_attach: true};
    const projection = await tools.exec_command({cmd: `python3 _lab/batches/20261202-d5305138/project_uploaded.py ${transferPath}`, workdir: root + "/codex-random", shell: "bash", login: false, max_output_tokens: 1000});
    if (projection.exit_code !== 0) throw Error(projection.output);
    const expected = JSON.parse(projection.output.trim()).partial;
    const parent = load("media_partial_commit");
    const result = await tools.mcp__codex_apps__github_create_tree({repository_full_name: repository, base_tree_sha: load("media_partial_tree"), tree_elements: additions.map(e => ({path: e.path, mode: e.mode, type: "blob", sha: e.sha}))});
    const tree = result.structuredContent?.sha;
    if (tree !== expected) throw Error("Artifact projection tree mismatch: " + tree + " / " + expected);
    const remaining = transfer.pending_blobs.length - Object.keys(attached).length - additions.length;
    const commit = await tools.mcp__codex_apps__github_create_commit({repository_full_name: repository, parent_sha: parent, tree_sha: tree, message: label + "\n\nDevelopment snapshot " + transfer.target_commit + "; " + remaining + " artifact paths in this delta remain pending. This is not final delivery."});
    const sha = commit.structuredContent?.sha;
    if (!/^[0-9a-f]{40}$/.test(sha || "")) throw Error("Artifact commit failed");
    const update = await tools.mcp__codex_apps__github_update_ref({repository_full_name: repository, branch_name: "lab/20261202-d5305138", sha, expected_sha: parent, force: false});
    if (update.structuredContent?.success !== true) throw Error("Conditional artifact ref update failed; inspect remote before retry");
    for (const entry of additions) attached[entry.path] = true;
    store("media_attached_paths", attached); store("media_partial_commit", sha); store("media_partial_tree", tree);
    const saved = await tools.exec_command({cmd: `python3 - <<'PY'\nimport json,datetime\nfrom pathlib import Path\np=Path("${root}/codex-random/_lab/batches/20261202-d5305138/transfers/attachments-${sha}.json")\np.write_text(json.dumps({"commit":"${sha}","parent":"${parent}","tree":"${tree}","target_snapshot":"${transfer.target_commit}","attached_paths":${additions.length},"remaining_paths_in_delta":${remaining},"verified_at":datetime.datetime.now(datetime.timezone.utc).isoformat()},indent=2)+'\\n')\nPY`, shell: "bash", login: false, max_output_tokens: 100});
    if (saved.exit_code !== 0) throw Error("Remote attachment succeeded but local receipt failed");
    return {commit: sha, tree, attached_this_round: additions.length, remaining};
  }

  return {readText, uploadOne, publishProjection, attachUploaded};
})()
