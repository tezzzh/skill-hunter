#!/usr/bin/env python3
"""Export double-blind annotation templates from pilot_corpus.jsonl.

    python3 benchmarks/wave2/export_annotation.py [--seed 20270102]

Writes annotation/packet_A.jsonl and annotation/packet_B.jsonl (one per annotator)
and annotation/key.csv (blind id -> item id, kept for the adjudicator).
Each packet holds the same items in a different seeded order under opaque ids.
It strips extractor_hypothesis, handbook_overlap, evidence roles and any system output, so
annotators see only evidence. Before writing, it checks that the corpus still
matches pilot_corpus.sha256.
"""
import argparse
import csv
import hashlib
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "annotation")
VERDICTS = ["compliant", "prose-only", "non-compliant", "n/a", "insufficient-evidence"]
HIDDEN = {"extractor_hypothesis", "handbook_overlap", "boundary_case", "redactions", "note"}
# Evidence "role" (enforcement / absence) is the extractor's reading and hints the verdict.
HIDDEN_NESTED = {"role"}


def strip(obj):
    if isinstance(obj, dict):
        return {k: strip(v) for k, v in sorted(obj.items()) if k not in HIDDEN_NESTED}
    if isinstance(obj, list):
        return [strip(x) for x in obj]
    return obj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20270102)
    args = ap.parse_args()

    corpus = os.path.join(HERE, "pilot_corpus.jsonl")
    with open(corpus, "rb") as fh:
        data = fh.read()
    with open(os.path.join(HERE, "pilot_corpus.sha256")) as fh:
        want = fh.read().split()[0]
    if hashlib.sha256(data).hexdigest() != want:
        raise SystemExit("pilot_corpus.jsonl does not match pilot_corpus.sha256; refusing to export")
    items = [json.loads(l) for l in data.decode("utf-8").splitlines() if l.strip()]

    os.makedirs(OUT, exist_ok=True)
    rng = random.Random(args.seed)
    key_rows = []
    for ann in ("A", "B"):
        order = items[:]
        rng.shuffle(order)
        with open(os.path.join(OUT, "packet_%s.jsonl" % ann), "w", encoding="utf-8") as fh:
            for n, it in enumerate(order, 1):
                blind = "%s-%02d" % (ann, n)
                key_rows.append({"blind_id": blind, "annotator": ann, "item_id": it["id"]})
                shown = strip({k: v for k, v in it.items() if k not in HIDDEN and k != "id"})
                fh.write(json.dumps({
                    "blind_id": blind,
                    "item": shown,
                    "answer": {
                        "verdict": None,
                        "verdict_options": VERDICTS,
                        "evidence_refs": [],
                        "confidence_1to5": None,
                        "notes": "",
                    },
                }, ensure_ascii=False) + "\n")
    with open(os.path.join(OUT, "key.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["blind_id", "annotator", "item_id"])
        w.writeheader()
        w.writerows(key_rows)
    # Leak check: the packets must not contain hidden field names.
    for ann in ("A", "B"):
        with open(os.path.join(OUT, "packet_%s.jsonl" % ann), encoding="utf-8") as fh:
            text = fh.read()
        for k in HIDDEN | HIDDEN_NESTED:
            if '"%s"' % k in text:
                raise SystemExit("packet_%s leaks field %s" % (ann, k))
    print("wrote annotation/packet_A.jsonl, packet_B.jsonl (%d items each), key.csv" % len(items))


if __name__ == "__main__":
    main()
