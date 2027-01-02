#!/usr/bin/env python3
"""Export double-blind annotation templates from pilot_corpus.jsonl.

    python3 benchmarks/wave2/export_annotation.py [--seed 20270102] [--corpus pilot|batch1]

Writes annotation/packet_A.jsonl and annotation/packet_B.jsonl (one per annotator)
and annotation/key.csv (blind id -> item id, kept for the adjudicator). With
--corpus batch1 it reads batch1_corpus.jsonl and writes to annotation/batch1/.
Each packet holds the same items in a different seeded order under opaque ids.
It strips extractor_hypothesis, handbook_overlap, evidence roles and any system output, so
annotators see only evidence. Before writing, it checks that the corpus still
matches its .sha256 file. After writing, it also checks that no original item id
appears in either packet.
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
    ap.add_argument("--corpus", choices=["pilot", "batch1"], default="pilot")
    args = ap.parse_args()
    name = "%s_corpus" % args.corpus
    out = OUT if args.corpus == "pilot" else os.path.join(OUT, args.corpus)

    corpus = os.path.join(HERE, name + ".jsonl")
    with open(corpus, "rb") as fh:
        data = fh.read()
    with open(os.path.join(HERE, name + ".sha256")) as fh:
        want = fh.read().split()[0]
    if hashlib.sha256(data).hexdigest() != want:
        raise SystemExit("%s.jsonl does not match %s.sha256; refusing to export" % (name, name))
    items = [json.loads(l) for l in data.decode("utf-8").splitlines() if l.strip()]

    os.makedirs(out, exist_ok=True)
    rng = random.Random(args.seed)
    key_rows = []
    for ann in ("A", "B"):
        order = items[:]
        rng.shuffle(order)
        with open(os.path.join(out, "packet_%s.jsonl" % ann), "w", encoding="utf-8") as fh:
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
    with open(os.path.join(out, "key.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["blind_id", "annotator", "item_id"])
        w.writeheader()
        w.writerows(key_rows)
    # Leak check: the packets must not contain hidden field names.
    for ann in ("A", "B"):
        with open(os.path.join(out, "packet_%s.jsonl" % ann), encoding="utf-8") as fh:
            text = fh.read()
        for k in HIDDEN | HIDDEN_NESTED:
            if '"%s"' % k in text:
                raise SystemExit("packet_%s leaks field %s" % (ann, k))
        for it in items:
            if it["id"] in text:
                raise SystemExit("packet_%s leaks item id %s" % (ann, it["id"]))
    rel = os.path.relpath(out, HERE)
    print("wrote %s/packet_A.jsonl, packet_B.jsonl (%d items each), key.csv" % (rel, len(items)))


if __name__ == "__main__":
    main()
