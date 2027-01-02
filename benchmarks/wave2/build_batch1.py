#!/usr/bin/env python3
"""Build Wave 2 batch 1 (12 new T2 items) from batch1_spec.json.

    python3 benchmarks/wave2/build_batch1.py [--cache-dir DIR | --no-cache]
        [--timing-out FILE] [--progress-file FILE]

Fetches only the files each item cites, one git-tree listing per repo, and the
files an absence grep needs, all at the pinned SHA. It never clones. Fetches go
through fetch.Fetcher, which caches SHA-pinned responses outside the repo
(default ~/.cache/skill-hunter-wave2/, or $SKILL_HUNTER_WAVE2_CACHE) and
refetches short or invalid bodies.

Spec extensions over pilot_spec.json:
  claim.repo        cite the claim from another pinned repo (the mechanism source)
  tree_counts       [{"suffixes": [...], "expect": N}] count of matching blobs in the target tree
  absence_grep      {"prefixes", "suffixes", "exclude_suffixes", "pattern", "skip_line", "expect_hits"}
A mismatch against any expectation stops the run.

Writes batch1_corpus.jsonl, batch1_corpus.sha256 and the timing CSV (default
batch1_timing.csv). After each item it writes the running count to
--progress-file (default $TEZ_PROGRESS_FILE). Python 3.8+, stdlib only.
"""
import argparse
import csv
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import redact  # noqa: E402
from fetch import Fetcher, resolve_cache_dir, sha256  # noqa: E402

RAW = "https://raw.githubusercontent.com/{repo}/{sha}/{path}"
TREE = "https://api.github.com/repos/{repo}/git/trees/{sha}?recursive=1"
BLOB = "https://github.com/{repo}/blob/{sha}/{path}#L{a}-L{b}"
N_ITEMS = 12


def cite(f, repo, sha, ref):
    text = f.get(RAW.format(repo=repo, sha=sha, path=ref["path"])).decode("utf-8")
    lines = text.splitlines()
    a, b = ref["lines"]
    if not (1 <= a <= b <= len(lines)):
        raise SystemExit("%s:%s-%s out of range (%d lines)" % (ref["path"], a, b, len(lines)))
    excerpt = "\n".join(lines[a - 1:b])
    if ref["must_contain"] not in excerpt:
        raise SystemExit("%s@%s:%s-%s does not contain %r" % (repo, ref["path"], a, b, ref["must_contain"]))
    out = {"repo": repo, "path": ref["path"], "lines": [a, b],
           "url": BLOB.format(repo=repo, sha=sha, path=ref["path"], a=a, b=b),
           "excerpt": excerpt, "file_sha256": sha256(text.encode("utf-8"))}
    if "role" in ref:
        out["role"] = ref["role"]
    return out


def tree_paths(f, repo, sha, trees):
    if repo not in trees:
        tree = f.get_json(TREE.format(repo=repo, sha=sha))
        if tree.get("truncated"):
            raise SystemExit("tree listing truncated for %s" % repo)
        trees[repo] = sorted(e["path"] for e in tree["tree"] if e["type"] == "blob")
    return trees[repo]


def build(f, spec, item, trees):
    repo = item["repo"]
    meta = spec["repos"][repo]
    sha = meta["sha"]
    lic = f.get(RAW.format(repo=repo, sha=sha, path=meta["license_path"])).decode("utf-8")
    if meta["license_must_contain"] not in lic:
        raise SystemExit("license check failed for %s" % repo)
    paths = tree_paths(f, repo, sha, trees)
    pset = set(paths)

    tree_results = []
    for tc in item.get("tree_checks", []):
        found = tc["path"] in pset
        if found != (tc["expect"] == "present"):
            raise SystemExit("%s: tree check failed for %s" % (item["id"], tc["path"]))
        tree_results.append({"path": tc["path"], "present": found})

    counts = []
    for tc in item.get("tree_counts", []):
        n = sum(p.endswith(tuple(tc["suffixes"])) for p in paths)
        if n != tc["expect"]:
            raise SystemExit("%s: %d files match %s, spec expects %d" % (item["id"], n, tc["suffixes"], tc["expect"]))
        counts.append({"suffixes": tc["suffixes"], "blobs_in_tree": len(paths), "matching": n})

    grep = None
    if "absence_grep" in item:
        g = item["absence_grep"]
        files = [p for p in paths if p.startswith(tuple(g["prefixes"])) and p.endswith(tuple(g["suffixes"]))
                 and not (g["exclude_suffixes"] and p.endswith(tuple(g["exclude_suffixes"])))]
        pat, skip = re.compile(g["pattern"]), re.compile(g["skip_line"])
        hits = []
        for p in files:
            body = f.get(RAW.format(repo=repo, sha=sha, path=p)).decode("utf-8", "replace")
            for n, line in enumerate(body.splitlines(), 1):
                if not skip.match(line) and pat.search(line):
                    hits.append("%s:%d" % (p, n))
        if len(hits) != g["expect_hits"]:
            raise SystemExit("%s: absence grep found %d hits, spec expects %d: %s" % (item["id"], len(hits), g["expect_hits"], hits[:5]))
        grep = {"prefixes": g["prefixes"], "suffixes": g["suffixes"], "exclude_suffixes": g["exclude_suffixes"],
                "pattern": g["pattern"], "skip_line": g["skip_line"], "files_scanned": len(files), "hits": hits}

    c = item["claim"]
    crepo = c.get("repo", repo)
    rec = {
        "id": item["id"], "tier": "T2", "domain": item["domain"],
        "repo": repo, "repo_url": "https://github.com/%s" % repo, "sha": sha,
        "license": meta["license"],
        "license_url": "https://github.com/%s/blob/%s/%s" % (repo, sha, meta["license_path"]),
        "invariant": item["invariant"], "counterexample": item["counterexample"],
        "claim": cite(f, crepo, spec["repos"][crepo]["sha"], c),
        "claim_chain": [cite(f, repo, sha, r) for r in item.get("claim_chain", [])],
        "evidence": [cite(f, repo, sha, r) for r in item["evidence"]],
        "tree_checks": tree_results, "tree_counts": counts,
        "handbook_overlap": item["handbook_overlap"],
        "boundary_case": bool(item.get("boundary_case")),
        "extractor_hypothesis": item["extractor_hypothesis"],
    }
    if crepo != repo:
        rec["claim_source"] = {"repo": crepo, "sha": spec["repos"][crepo]["sha"],
                               "license": spec["repos"][crepo]["license"]}
    if grep is not None:
        rec["absence_grep"] = grep
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache-dir", default=None)
    ap.add_argument("--no-cache", action="store_true", help="fetch everything, read and write no cache")
    ap.add_argument("--timing-out", default=os.path.join(HERE, "batch1_timing.csv"))
    ap.add_argument("--progress-file", default=os.environ.get("TEZ_PROGRESS_FILE", ""))
    args = ap.parse_args()

    with open(os.path.join(HERE, "batch1_spec.json"), encoding="utf-8") as fh:
        spec = json.load(fh)
    items = spec["t2"]
    if len(items) != N_ITEMS:
        raise SystemExit("batch 1 must have exactly %d items, spec has %d" % (N_ITEMS, len(items)))

    cache_dir = resolve_cache_dir(args.cache_dir, args.no_cache)
    print("cache: %s" % (cache_dir or "off"))
    f = Fetcher(cache_dir)
    trees, records, timing = {}, [], []
    t_all = time.monotonic()
    for n, item in enumerate(items, 1):
        f.reset()
        t0 = time.monotonic()
        rec = build(f, spec, item, trees)
        line = json.dumps(rec, ensure_ascii=False, sort_keys=True)
        hits = redact.scan(line)
        if hits:
            raise SystemExit("%s: secret scan hit, not writing corpus: %s" % (item["id"], hits))
        total = time.monotonic() - t0
        records.append(line)
        timing.append({"id": item["id"], "repo": item["repo"], "seconds_total": round(total, 3),
                       "seconds_network": round(f.seconds, 3), "http_requests": f.requests,
                       "cache_hits": f.cache_hits, "bytes_fetched": f.bytes, "retries": f.retries})
        if args.progress_file:
            with open(args.progress_file, "w") as pf:
                pf.write("%d\n" % n)
        print("[%d/%d] %s %.2fs (net %.2fs, %d req, %d cache hits)" % (n, N_ITEMS, item["id"], total, f.seconds, f.requests, f.cache_hits))

    corpus = os.path.join(HERE, "batch1_corpus.jsonl")
    with open(corpus, "w", encoding="utf-8") as fh:
        fh.write("\n".join(records) + "\n")
    with open(corpus, "rb") as fh:
        digest = sha256(fh.read())
    with open(os.path.join(HERE, "batch1_corpus.sha256"), "w") as fh:
        fh.write("%s  batch1_corpus.jsonl\n" % digest)
    with open(args.timing_out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(timing[0]))
        w.writeheader()
        w.writerows(timing)
    print("wrote batch1_corpus.jsonl (%d items), sha256 %s, total %.1fs" % (N_ITEMS, digest, time.monotonic() - t_all))


if __name__ == "__main__":
    main()
