"""Development-slice helpers.

thresholds NODES START TARGET...: print the node threshold whose circuit (layers >= START, feature plus error
nodes, the same mask rule as src/donor_ablation.py) is closest to each TARGET size.
summary JSONL...: faithfulness per arm and file, and the per-pair donor gap d_i with its SD (seeds averaged per pair).
"""
import json
import statistics
import sys

import torch as t
from safetensors.torch import load_file


def count(effects, start, thr):
    n = 0
    for k, v in effects.items():
        name = k.rsplit(".", 1)[0]
        layer = -1 if name == "embed" else int(name.split("_")[1])
        if layer >= start:
            n += int((v.abs() > thr).sum())
    return n


def thresholds(path, start, targets):
    eff = load_file(path)
    grid = [float(x) for x in t.logspace(-4, 0, 161)]
    sizes = [(thr, count(eff, start, thr)) for thr in grid]
    out = {}
    for tgt in targets:
        thr, n = min(sizes, key=lambda s: (abs(s[1] - tgt), s[0]))
        out[str(tgt)] = {"threshold": round(thr, 6), "n_nodes": n}
    print(json.dumps(out))


def summary(paths):
    by_file = {}
    for p in paths:
        rows = [json.loads(line) for line in open(p)]
        mean = {k: statistics.fmean(r[k] for r in rows) for k in ("full", "empty_mean", "mean", "donor_same", "donor_opposite")}
        denom = mean["full"] - mean["empty_mean"]
        faith = {k: (mean[k] - mean["empty_mean"]) / denom for k in ("mean", "donor_same", "donor_opposite")}
        by_file[p] = {"n_pairs": len(rows), "n_nodes": rows[0]["n_nodes"], "threshold": rows[0]["threshold"],
                      "seed": rows[0]["seed"], "mean_metric": mean, "faithfulness": faith,
                      "d": [(r["donor_same"] - r["donor_opposite"]) / denom for r in rows]}
    groups = {}
    for p, v in by_file.items():
        groups.setdefault(v["threshold"], []).append(v)
    spread = {}
    for thr, vs in groups.items():
        n = vs[0]["n_pairs"]
        d = [statistics.fmean(v["d"][i] for v in vs) for i in range(n)]
        spread[str(thr)] = {"seeds": len(vs), "n_pairs": n, "mean_d": statistics.fmean(d), "sd_d": statistics.stdev(d),
                            "half_width_95_at_n120": 1.96 * statistics.stdev(d) / 120 ** 0.5}
    for v in by_file.values():
        del v["d"]
    print(json.dumps({"files": by_file, "per_pair_spread": spread}, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "thresholds":
        thresholds(sys.argv[2], int(sys.argv[3]), [int(x) for x in sys.argv[4:]])
    else:
        summary(sys.argv[2:])
