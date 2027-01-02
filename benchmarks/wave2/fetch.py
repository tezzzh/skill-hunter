#!/usr/bin/env python3
"""HTTP fetching for the Wave 2 corpus builders, with an on-disk cache outside the repo.

Fetcher(cache_dir=None | path).get(url) / .get_json(url)

Only URLs pinned to a 40-hex commit SHA are cached, because their content cannot
change: raw.githubusercontent.com/<owner>/<repo>/<sha>/<path> and
api.github.com/repos/<owner>/<repo>/git/trees/<sha>?recursive=1. Anything else is
always fetched.

Cache layout (one folder per repo@SHA):
    <cache_dir>/<owner>__<repo>@<sha>/tree.json
    <cache_dir>/<owner>__<repo>@<sha>/raw/<path>

Default cache_dir: $SKILL_HUNTER_WAVE2_CACHE, else ~/.cache/skill-hunter-wave2/.
resolve_cache_dir() refuses any directory inside this git checkout, so cached
files cannot end up in a commit.

Truncation: curl can exit 0 with a short body (seen in the sh-20270102-009 pilot on
a ~700 KB tree response). get() compares the bytes received with Content-Length
when the server sends one and refetches on a mismatch; get_json() also refetches
when the body is not valid JSON. A body is written to the cache only after it
passed those checks. Python 3.8+, stdlib only; needs curl.

Auth: if $GITHUB_TOKEN is set, api.github.com requests send it as a header read by
curl from stdin (`-H @-`), so the token is not in argv. Unauthenticated API calls
are limited to 60 per hour, which a cold batch-1 run exceeds.
"""
import hashlib
import json
import os
import re
import subprocess
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
DEFAULT_CACHE = os.path.join(os.path.expanduser("~"), ".cache", "skill-hunter-wave2")

RAW_RE = re.compile(r"^https://raw\.githubusercontent\.com/([^/]+)/([^/]+)/([0-9a-f]{40})/(.+)$")
TREE_RE = re.compile(r"^https://api\.github\.com/repos/([^/]+)/([^/]+)/git/trees/([0-9a-f]{40})\?recursive=1$")
SIZE_MARK = b"\n__SH_SIZE__:"


def resolve_cache_dir(arg=None, no_cache=False):
    """Pick the cache dir, or None when caching is off. Exits if it is inside the repo."""
    if no_cache:
        return None
    d = arg or os.environ.get("SKILL_HUNTER_WAVE2_CACHE") or DEFAULT_CACHE
    d = os.path.realpath(os.path.expanduser(d))
    root = os.path.realpath(REPO_ROOT)
    if d == root or d.startswith(root + os.sep):
        raise SystemExit("cache dir %s is inside the git checkout %s; use a path outside it" % (d, root))
    return d


def cache_path(cache_dir, url):
    """Cache file for a SHA-pinned URL, or None if the URL is not cacheable."""
    if not cache_dir:
        return None
    m = RAW_RE.match(url)
    if m:
        owner, repo, sha, path = m.groups()
        parts = [p for p in path.split("/") if p not in ("", ".", "..")]
        return os.path.join(cache_dir, "%s__%s@%s" % (owner, repo, sha), "raw", *parts)
    m = TREE_RE.match(url)
    if m:
        owner, repo, sha = m.groups()
        return os.path.join(cache_dir, "%s__%s@%s" % (owner, repo, sha), "tree.json")
    return None


class Fetcher:
    """GET with per-item accounting of requests, bytes, seconds, retries and cache hits."""

    def __init__(self, cache_dir=None, user_agent="skill-hunter-wave2", attempts=3):
        self.cache_dir = cache_dir
        self.user_agent = user_agent
        self.attempts = attempts
        self.memo = {}
        self.reset()

    def reset(self):
        self.requests = 0
        self.bytes = 0
        self.seconds = 0.0
        self.retries = 0
        self.cache_hits = 0

    def _curl(self, url):
        t0 = time.monotonic()
        gh_auth = os.environ.get("GITHUB_TOKEN", "")
        auth = url.startswith("https://api.github.com/") and gh_auth
        # curl, not urllib: the pilot machine's python.org 3.9 build has no CA bundle
        # (CERTIFICATE_VERIFY_FAILED), while curl uses the system trust store.
        r = subprocess.run(["curl", "-sSfL", "--max-time", "60", "--retry", "2", "--retry-all-errors", "-A", self.user_agent,
                            "-w", SIZE_MARK.decode() + "%{size_download}:%header{content-length}"]
                           + (["-H", "@-"] if auth else []) + [url],
                           input=("Authorization: Bearer %s\n" % gh_auth).encode() if auth else None,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.seconds += time.monotonic() - t0
        self.requests += 1
        if r.returncode != 0:
            raise SystemExit("fetch failed (curl exit %d): %s: %s" % (r.returncode, url, r.stderr.decode().strip()))
        k = r.stdout.rfind(SIZE_MARK)
        body, tail = r.stdout[:k], r.stdout[k + len(SIZE_MARK):].decode()
        self.bytes += len(body)
        got, _, want = tail.partition(":")
        # Content-Length is the size on the wire; with gzip it differs from the body,
        # but curl without --compressed asks for no encoding, so they must match.
        complete = not want.strip() or int(got) == int(want.strip())
        return body, complete

    def _fetch(self, url, validate=None):
        path = cache_path(self.cache_dir, url)
        if path and os.path.exists(path):
            with open(path, "rb") as fh:
                body = fh.read()
            if validate is None or validate(body):
                self.cache_hits += 1
                return body
            os.remove(path)  # a bad cache entry is dropped and refetched
        for k in range(self.attempts):
            body, complete = self._curl(url)
            ok = complete and (validate is None or validate(body))
            if ok:
                if path:
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path))
                    with os.fdopen(fd, "wb") as fh:
                        fh.write(body)
                    os.replace(tmp, path)
                return body
            self.retries += 1
            print("  retry %d/%d: %s body from %s" % (k + 1, self.attempts,
                                                      "short" if not complete else "invalid", url))
        raise SystemExit("giving up: %s was short or invalid %d times" % (url, self.attempts))

    def get(self, url):
        if url not in self.memo:
            self.memo[url] = self._fetch(url)
        return self.memo[url]

    def get_json(self, url):
        def valid(body):
            try:
                json.loads(body)
                return True
            except ValueError:
                return False
        if url not in self.memo:
            self.memo[url] = self._fetch(url, valid)
        return json.loads(self.memo[url])


def sha256(data):
    return hashlib.sha256(data).hexdigest()
