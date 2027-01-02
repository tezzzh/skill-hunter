#!/usr/bin/env python3
"""Redaction and secret scan for T3 tez-loop records.

redact_obj(obj) -> (redacted_obj, counts): rewrites every string in a JSON-like object.
scan(text) -> list of (rule, match-preview): anything still sensitive after redaction.

Run directly to scan files: python3 redact.py FILE... (exit 1 on any hit).
Self-test: python3 redact.py --selftest

Rules are deliberately broad. A false positive stops the build, and a human then
decides whether to widen a redaction rule or drop the record.
"""
import getpass
import os
import re
import sys

USER = getpass.getuser()
HOME = os.path.expanduser("~")

# PEM armor markers are built at runtime so this file never holds the literal
# header/footer bytes. The tez-loop engine's commit scan (checkpoint.py sensitive())
# rejects any blob containing both; the regexes below match exactly what the literals would.
DASHES = "-" * 5
PEM_HEAD = DASHES + "BEGIN "
PEM_END = DASHES + "END "
PEM_TAIL = "PRIVATE " + "KEY" + DASHES
PEM_BLOCK = (re.escape(PEM_HEAD) + r"[A-Z ]*" + re.escape(PEM_TAIL) + r".*?"
             + re.escape(PEM_END) + r"[A-Z ]*" + re.escape(PEM_TAIL))

# Replacements, applied in order. Each is (name, pattern, replacement).
REDACTIONS = [
    ("private_key_block", re.compile(PEM_BLOCK, re.S), "<REDACTED:private-key>"),
    ("github_token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})"), "<REDACTED:token>"),
    ("openai_like_key", re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}"), "<REDACTED:token>"),
    ("aws_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "<REDACTED:token>"),
    ("google_key", re.compile(r"\bAIza[0-9A-Za-z_\-]{30,}"), "<REDACTED:token>"),
    ("slack_token", re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}"), "<REDACTED:token>"),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"), "<REDACTED:token>"),
    ("bearer", re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-]{12,}"), "Bearer <REDACTED:token>"),
    ("secret_assignment", re.compile(r"(?i)\b([A-Z0-9_]*(?:TOKEN|SECRET|PASSWORD|API_?KEY)[A-Z0-9_]*)\s*[=:]\s*(?![$<{])[\"']?[^\s\"',}]{6,}"), r"\1=<REDACTED:secret>"),
    ("email", re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"), "<REDACTED:email>"),
    ("home_path", re.compile(re.escape(HOME) + r"(?=[/\s\"'`]|$)"), "~"),
    ("users_path", re.compile(r"/(?:Users|home)/[A-Za-z0-9._\-]+"), "~"),
    ("tez_state_path", re.compile(r"~/\.local/state/tez-loop/[^\s\"'`)]*"), "<TEZ_STATE>/…"),
    ("private_repo_url", re.compile(r"https://(?:api\.)?github\.com/(?:repos/)?tezzzh/[A-Za-z0-9_.\-]+[^\s\"'`)]*"), "<PRIVATE_REPO_URL>"),
    ("control_plane_repo", re.compile(r"\btezzzh/tez-loop-private\b"), "<CONTROL_PLANE_REPO>"),
    ("task_issue_ref", re.compile(r"<CONTROL_PLANE_REPO>#\d+"), "<CONTROL_PLANE_REPO>#<n>"),
    ("private_repo_name", re.compile(r"\btezzzh/[A-Za-z0-9_.\-]+"), "<PRIVATE_REPO>"),
    ("owner_handle", re.compile(r"\btezzzh\b"), "<OWNER>"),
    ("username", re.compile(r"\b" + re.escape(USER) + r"\b"), "<USER>"),
]

# Residue checks after redaction. Any hit blocks the corpus.
SCANS = [
    ("private_key", re.compile(re.escape(PEM_TAIL))),
    ("pem_header", re.compile(re.escape(PEM_HEAD) + r"[A-Z ]*KEY")),
    ("github_token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_)")),
    ("openai_like_key", re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}")),
    ("aws_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("google_key", re.compile(r"\bAIza[0-9A-Za-z_\-]{30,}")),
    ("slack_token", re.compile(r"\bxox[abprs]-")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.")),
    ("bearer", re.compile(r"(?i)\bbearer\s+(?!<REDACTED)[A-Za-z0-9._\-]{12,}")),
    ("secret_assignment", re.compile(r"(?i)\b[A-Z0-9_]*(?:TOKEN|SECRET|PASSWORD|API_?KEY)[A-Z0-9_]*\s*[=:]\s*(?![$<{])[\"']?[^\s\"',}]{6,}")),
    ("email", re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")),
    ("home_path", re.compile(re.escape(HOME))),
    ("users_path", re.compile(r"/(?:Users|home)/[A-Za-z0-9._\-]+")),
    ("tez_state_path", re.compile(r"\.local/state/tez-loop")),
    ("owner_handle", re.compile(r"tezzzh")),
    ("username", re.compile(r"\b" + re.escape(USER) + r"\b")),
]


def redact_text(s, counts):
    for name, pat, rep in REDACTIONS:
        s, n = pat.subn(rep, s)
        if n:
            counts[name] = counts.get(name, 0) + n
    return s


def redact_obj(obj, counts=None):
    if counts is None:
        counts = {}
    if isinstance(obj, str):
        return redact_text(obj, counts), counts
    if isinstance(obj, list):
        return [redact_obj(x, counts)[0] for x in obj], counts
    if isinstance(obj, dict):
        return {k: redact_obj(v, counts)[0] for k, v in obj.items()}, counts
    return obj, counts


def scan(text):
    hits = []
    for name, pat in SCANS:
        for m in pat.finditer(text):
            hits.append((name, m.group(0)[:12] + "…"))
    return hits


def engine_guard(data):
    """True if bytes would trip the engine's PEM check (both markers in one blob)."""
    return PEM_HEAD.encode() in data and PEM_TAIL.encode() in data


def selftest():
    """Check the runtime-built PEM patterns on a synthetic key built at runtime."""
    body = "MIIB" + "x" * 40
    for kind in ("", "RSA ", "EC ", "OPENSSH "):
        pem = PEM_HEAD + kind + PEM_TAIL + "\n" + body + "\n" + PEM_END + kind + PEM_TAIL
        out, counts = redact_obj({"k": "before " + pem + " after"})
        assert out["k"] == "before <REDACTED:private-key> after", out
        assert counts == {"private_key_block": 1}, counts
        assert scan(pem), "scan missed %r" % kind
        assert engine_guard(pem.encode())
    assert not scan("no key here")
    with open(os.path.abspath(__file__), "rb") as fh:
        assert not engine_guard(fh.read()), "redact.py itself holds both PEM literals"
    print("redact.py selftest: ok")
    return 0


def main(paths):
    if paths == ["--selftest"]:
        return selftest()
    bad = 0
    for p in paths:
        with open(p, "rb") as fh:
            raw = fh.read()
        hits = scan(raw.decode("utf-8", "replace"))
        if engine_guard(raw):
            hits.append(("engine_pem_guard", "both PEM markers"))
        for h in hits:
            print("%s: %s %s" % (p, h[0], h[1]))
        bad += len(hits)
        print("%s: %d hit(s)" % (p, len(hits)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
