#!/usr/bin/env python3
"""Build the Wave 2 pilot corpus (8 atomic items) from pilot_spec.json.

    python3 benchmarks/wave2/build_pilot.py [--logs-dir DIR] [--progress-file FILE]

T2: fetches only the files named in the spec at the pinned SHA from
raw.githubusercontent.com (via curl), plus one git-tree listing per repo from the GitHub API.
It never clones a repository. Each cited line range must contain its `must_contain`
string or the run stops.

T3: reads a few small files from one tez-loop task log dir, redacts them
(redact.py), and stops if the secret scan finds anything.

Writes pilot_corpus.jsonl, pilot_corpus.sha256 and pilot_timing.csv next to this
script. After each item it writes the running count to --progress-file
(default $TEZ_PROGRESS_FILE, skipped if unset). Python 3.8+, stdlib only.
"""
import argparse
import csv
import hashlib
import json
import os
import re
import sys
import subprocess
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import redact  # noqa: E402

RAW = "https://raw.githubusercontent.com/{repo}/{sha}/{path}"
TREE = "https://api.github.com/repos/{repo}/git/trees/{sha}?recursive=1"
BLOB = "https://github.com/{repo}/blob/{sha}/{path}#L{a}-L{b}"

T3_FILES = ["agent_reported.json", "hook_collected.json", "hook.log", "pr_body.md", "attempt-1.jsonl"]


class Fetcher:
    """HTTP GET with per-item accounting of requests, bytes and seconds."""

    def __init__(self):
        self.cache = {}
        self.reset()

    def reset(self):
        self.requests = 0
        self.bytes = 0
        self.seconds = 0.0
        self.retries = 0

    def get(self, url):
        if url in self.cache:
            return self.cache[url]
        # curl, not urllib: the pilot machine's python.org 3.9 build has no CA bundle
        # (CERTIFICATE_VERIFY_FAILED), while curl uses the system trust store.
        t0 = time.monotonic()
        r = subprocess.run(["curl", "-sSfL", "--max-time", "30", "--retry", "2",
                            "-A", "skill-hunter-pilot", url], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if r.returncode != 0:
            raise SystemExit("fetch failed (curl exit %d): %s: %s" % (r.returncode, url, r.stderr.decode().strip()))
        body = r.stdout
        self.seconds += time.monotonic() - t0
        self.requests += 1
        self.bytes += len(body)
        self.cache[url] = body
        return body

    def get_json(self, url, attempts=3):
        # Seen in the sh-20270102-009 pilot: curl exited 0 but the ~700 KB tree body was
        # cut short (JSONDecodeError at char 245047). Refetch a bounded number of times.
        for k in range(attempts):
            try:
                return json.loads(self.get(url))
            except ValueError as e:
                self.cache.pop(url, None)
                self.retries += 1
                print("  retry %d/%d: bad JSON from %s (%s)" % (k + 1, attempts, url, e))
        raise SystemExit("giving up: %s returned invalid JSON %d times" % (url, attempts))


def cite(f, repo, sha, ref):
    text = f.get(RAW.format(repo=repo, sha=sha, path=ref["path"])).decode("utf-8")
    lines = text.splitlines()
    a, b = ref["lines"]
    if not (1 <= a <= b <= len(lines)):
        raise SystemExit("%s:%s-%s out of range (%d lines)" % (ref["path"], a, b, len(lines)))
    excerpt = "\n".join(lines[a - 1:b])
    if ref["must_contain"] not in excerpt:
        raise SystemExit("%s:%s-%s does not contain %r" % (ref["path"], a, b, ref["must_contain"]))
    out = {
        "path": ref["path"],
        "lines": [a, b],
        "url": BLOB.format(repo=repo, sha=sha, path=ref["path"], a=a, b=b),
        "excerpt": excerpt,
        "file_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
    }
    if "role" in ref:
        out["role"] = ref["role"]
    return out


def build_t2(f, spec, item, trees):
    repo = item["repo"]
    meta = spec["repos"][repo]
    sha = meta["sha"]
    lic = f.get(RAW.format(repo=repo, sha=sha, path=meta["license_path"])).decode("utf-8")
    if meta["license_must_contain"] not in lic:
        raise SystemExit("license check failed for %s" % repo)
    if repo not in trees:
        tree = f.get_json(TREE.format(repo=repo, sha=sha))
        if tree.get("truncated"):
            raise SystemExit("tree listing truncated for %s" % repo)
        trees[repo] = {e["path"] for e in tree["tree"]}
    paths = trees[repo]
    tree_results = []
    for tc in item.get("tree_checks", []):
        found = tc["path"] in paths
        if found != (tc["expect"] == "present"):
            raise SystemExit("%s: tree check failed for %s" % (item["id"], tc["path"]))
        tree_results.append({"path": tc["path"], "present": found})
    grep = None
    if "absence_grep" in item:
        g = item["absence_grep"]
        files = sorted(p for p in paths if p.startswith(g["dir"] + "/") and p.endswith(g["suffix"]))
        hits = []
        for p in files:
            body = f.get(RAW.format(repo=repo, sha=sha, path=p)).decode("utf-8")
            for n, line in enumerate(body.splitlines(), 1):
                if re.search(g["pattern"], line, re.I):
                    hits.append("%s:%d" % (p, n))
        grep = {"dir": g["dir"], "pattern": g["pattern"], "files_scanned": len(files), "hits": hits}
    rec = {
        "id": item["id"],
        "tier": "T2",
        "domain": item["domain"],
        "repo": repo,
        "repo_url": "https://github.com/%s" % repo,
        "sha": sha,
        "license": meta["license"],
        "license_url": "https://github.com/%s/blob/%s/%s" % (repo, sha, meta["license_path"]),
        "invariant": item["invariant"],
        "counterexample": item["counterexample"],
        "claim": cite(f, repo, sha, item["claim"]),
        "claim_chain": [cite(f, repo, sha, r) for r in item.get("claim_chain", [])],
        "evidence": [cite(f, repo, sha, r) for r in item["evidence"]],
        "tree_checks": tree_results,
        "handbook_overlap": item["handbook_overlap"],
        "boundary_case": bool(item.get("boundary_case")),
        "extractor_hypothesis": item["extractor_hypothesis"],
    }
    if grep is not None:
        rec["absence_grep"] = grep
    return rec


def task_prompt(jsonl_path):
    """Return the '## 任务' section of the first user message in a pi session log."""
    with open(jsonl_path, encoding="utf-8") as fh:
        for line in fh:
            try:
                o = json.loads(line)
            except ValueError:
                continue
            if o.get("type") != "message_end" or o["message"].get("role") != "user":
                continue
            text = "".join(c.get("text", "") for c in o["message"]["content"] if c.get("type") == "text")
            k = text.find("## 任务")
            if k < 0:
                raise SystemExit("no task section in %s" % jsonl_path)
            end = text.find("\n## ", k + 1)
            return text[k:end if end > 0 else len(text)].strip()
    raise SystemExit("no user message in %s" % jsonl_path)


def build_t3(item, logs_dir):
    d = os.path.join(logs_dir, item["task_dir"])
    sources = []
    for name in T3_FILES:
        p = os.path.join(d, name)
        if os.path.exists(p):
            with open(p, "rb") as fh:
                data = fh.read()
            sources.append({"name": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    names = {s["name"] for s in sources}
    for need in ("agent_reported.json", "hook_collected.json", "hook.log", "attempt-1.jsonl"):
        if need not in names:
            raise SystemExit("%s: missing %s" % (item["task_dir"], need))

    def load(name):
        with open(os.path.join(d, name), encoding="utf-8") as fh:
            return fh.read()

    # hook.log: keep only engine step lines, drop install output and raw API JSON.
    events = re.findall(r"\[\d{4}-\d\d-\d\dT[^\]]+\] \[hook\.sh\] [^\n\[{]*", load("hook.log"))
    raw = {
        "task_prompt": task_prompt(os.path.join(d, "attempt-1.jsonl")),
        "agent_reported": json.loads(load("agent_reported.json")),
        "hook_collected": json.loads(load("hook_collected.json")),
        "hook_events": [e.rstrip() for e in events],
        "pr_body": load("pr_body.md") if "pr_body.md" in names else None,
    }
    artifacts, counts = redact.redact_obj(raw)
    return {
        "id": item["id"],
        "tier": "T3",
        "domain": item["domain"],
        "task_dir": item["task_dir"],
        "source": "tez-loop logs/<task_dir>/ (local, not public)",
        "source_files": sources,
        "invariant": item["invariant"],
        "counterexample": item["counterexample"],
        "artifacts": artifacts,
        "redactions": counts,
        "note": item.get("note", ""),
        "handbook_overlap": item["handbook_overlap"],
        "boundary_case": bool(item.get("boundary_case")),
        "extractor_hypothesis": item["extractor_hypothesis"],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--logs-dir", default=os.path.expanduser("~/.local/state/tez-loop/tez-loop-private/logs"))
    ap.add_argument("--progress-file", default=os.environ.get("TEZ_PROGRESS_FILE", ""))
    args = ap.parse_args()

    with open(os.path.join(HERE, "pilot_spec.json"), encoding="utf-8") as fh:
        spec = json.load(fh)
    items = [("T2", i) for i in spec["t2"]] + [("T3", i) for i in spec["t3"]]
    if len(items) != 8:
        raise SystemExit("pilot must have exactly 8 items, spec has %d" % len(items))

    f = Fetcher()
    trees = {}
    records, timing = [], []
    for n, (tier, item) in enumerate(items, 1):
        f.reset()
        t0 = time.monotonic()
        rec = build_t2(f, spec, item, trees) if tier == "T2" else build_t3(item, args.logs_dir)
        line = json.dumps(rec, ensure_ascii=False, sort_keys=True)
        hits = redact.scan(line)
        if hits:
            raise SystemExit("%s: secret scan hit, not writing corpus: %s" % (item["id"], hits))
        total = time.monotonic() - t0
        records.append(line)
        timing.append({
            "id": item["id"], "tier": tier, "seconds_total": round(total, 3),
            "seconds_network": round(f.seconds, 3), "seconds_local": round(total - f.seconds, 3),
            "http_requests": f.requests, "bytes_fetched": f.bytes, "json_retries": f.retries,
        })
        if args.progress_file:
            with open(args.progress_file, "w") as pf:
                pf.write("%d\n" % n)
        print("[%d/8] %s %.2fs (net %.2fs, %d req)" % (n, item["id"], total, f.seconds, f.requests))

    corpus = os.path.join(HERE, "pilot_corpus.jsonl")
    with open(corpus, "w", encoding="utf-8") as fh:
        fh.write("\n".join(records) + "\n")
    with open(corpus, "rb") as fh:
        digest = hashlib.sha256(fh.read()).hexdigest()
    with open(os.path.join(HERE, "pilot_corpus.sha256"), "w") as fh:
        fh.write("%s  pilot_corpus.jsonl\n" % digest)
    with open(os.path.join(HERE, "pilot_timing.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(timing[0]))
        w.writeheader()
        w.writerows(timing)
    print("wrote pilot_corpus.jsonl (8 items), sha256 %s" % digest)


if __name__ == "__main__":
    main()
