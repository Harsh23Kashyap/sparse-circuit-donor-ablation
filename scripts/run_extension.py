"""Extension run on the evaluation cohort, as PROTOCOL.md Methods step 3 with AMENDMENT-1 thresholds.

1. Cohort: simple_test.json through the upstream filter (scripts/discover_nodes.keep_rows), up to 120 pairs,
   written once to results/extension/cohort.jsonl.
2. The sealed runner src/donor_ablation.py for seeds 0 to 4 at the ~300-node (0.009441) and ~1000-node (0.001778)
   thresholds, start layer 2: 10 calls, one gzip receipt each, one progress line per call.
Stops at the first failing call and keeps its receipt.
"""
import datetime
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(PKG))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
sys.path.insert(0, os.path.join(PKG, "scripts"))
from prt import integrity  # noqa: E402

MODEL = os.path.join(ROOT, "cache/models/EleutherAI/pythia-70m-deduped@e93a9faa9c77e5d09219f6c868bfc7a1bd65593c")
SAES = os.path.join(ROOT, "cache/models/saprmarks-pythia-70m-deduped-saes-st")
TEST = os.path.join(ROOT, "cache/repos/feature-circuits/data/simple_test.json")
NODES = os.path.join(PKG, "results/dev/nodes.safetensors")
PY = os.path.join(PKG, "environment/.venv/bin/python")
OUT = os.path.join(PKG, "results/extension")
THRESHOLDS = (0.009441, 0.001778)
SEEDS = range(5)


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def main():
    changed = integrity.check_seal(PKG)
    if changed:
        sys.exit("seal broken: " + "; ".join(changed))
    os.makedirs(os.path.join(OUT, "receipts"), exist_ok=True)
    progress = os.path.join(OUT, "progress.jsonl")
    cohort = os.path.join(OUT, "cohort.jsonl")

    from transformers import AutoTokenizer
    from discover_nodes import keep_rows
    tok = AutoTokenizer.from_pretrained(MODEL)
    rows = [json.loads(line) for line in open(TEST)]
    kept = keep_rows(rows, tok)[:120]
    with integrity.open_new(cohort) as f:
        for r in kept:
            f.write(json.dumps(r) + "\n")
    integrity.append_progress(progress, {"time": now(), "step": "cohort", "rows_in": len(rows), "kept": len(kept)})

    for thr in THRESHOLDS:
        for s in SEEDS:
            out = os.path.join(OUT, f"seed{s}-T{thr}.jsonl")
            cmd = [PY, os.path.join(PKG, "src/donor_ablation.py"), "--model_dir", MODEL, "--sae_dir", SAES,
                   "--nodes", NODES, "--data", cohort, "--threshold", str(thr), "--start_layer", "2",
                   "--seed", str(s), "--out", out]
            rec = integrity.run_with_receipt(cmd, os.path.join(OUT, "receipts", f"seed{s}-T{thr}.json.gz"),
                                             cwd=PKG, timeout=1800, inputs=(cohort, NODES))
            integrity.append_progress(progress, {"time": now(), "step": "arm-run", "threshold": thr, "seed": s,
                                                 "returncode": rec["returncode"], "seconds": rec["seconds"],
                                                 "out": os.path.relpath(out, PKG)})
            if rec["returncode"] != 0:
                sys.exit(f"call failed: seed {s} threshold {thr} returncode {rec['returncode']}")


if __name__ == "__main__":
    main()
