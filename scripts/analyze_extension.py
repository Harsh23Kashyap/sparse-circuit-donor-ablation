"""Primary endpoint and analysis plan of PROTOCOL.md on results/extension/*.jsonl.

d_i = (m_same,i - m_opp,i) / (mean m(full) - mean m(empty)), seeds averaged within pair; interval is a cluster
bootstrap over noun lemmas (10000 resamples, seed 0). Writes results/extension-summary.json (new file only).
"""
import json
import os
import random
import statistics
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(PKG)), "toolkit"))
from prt import integrity  # noqa: E402

EXT = os.path.join(PKG, "results/extension")
PRIMARY, MECH = 0.009441, 0.001778


def lemma(row):
    """Singular noun of the pair: the clean noun for singular cases, the patch noun for plural cases."""
    prefix = row["clean_prefix"] if row["case"] == "singular" else row["patch_prefix"]
    return prefix.split()[-1].lower()


def per_threshold(thr, cohort):
    files = [os.path.join(EXT, f"seed{s}-T{thr}.jsonl") for s in range(5)]
    runs = [[json.loads(line) for line in open(p)] for p in files]
    n = len(cohort)
    assert all(len(r) == n for r in runs)
    arms = ("full", "empty_mean", "mean", "donor_same", "donor_opposite")
    mean = {k: statistics.fmean(statistics.fmean(r[i][k] for r in runs) for i in range(n)) for k in arms}
    denom = mean["full"] - mean["empty_mean"]
    d = [statistics.fmean((r[i]["donor_same"] - r[i]["donor_opposite"]) / denom for r in runs) for i in range(n)]
    same_minus_mean = [statistics.fmean(r[i]["donor_same"] - r[i]["mean"] for r in runs) for i in range(n)]
    opp_minus_mean = [statistics.fmean(r[i]["donor_opposite"] - r[i]["mean"] for r in runs) for i in range(n)]
    discordant = sum(1 for a, b in zip(same_minus_mean, opp_minus_mean) if a * b < 0)

    clusters = {}
    for i, row in enumerate(cohort):
        clusters.setdefault(lemma(row), []).append(i)
    keys = sorted(clusters)
    rng = random.Random(0)
    boots = []
    for _ in range(10000):
        idx = [i for k in (rng.choice(keys) for _ in keys) for i in clusters[k]]
        boots.append(statistics.fmean(d[i] for i in idx))
    boots.sort()
    lo, hi = boots[249], boots[9749]

    faith = {k: (mean[k] - mean["empty_mean"]) / denom for k in ("mean", "donor_same", "donor_opposite")}
    by_case = {c: statistics.fmean(d[i] for i in range(n) if cohort[i]["case"] == c) for c in ("singular", "plural")}
    n_case = {c: sum(1 for row in cohort if row["case"] == c) for c in ("singular", "plural")}
    return {"threshold": thr, "n_nodes": runs[0][0]["n_nodes"], "n_pairs": n, "n_lemmas": len(keys),
            "mean_metric": mean, "faithfulness": faith, "mean_d": statistics.fmean(d), "sd_d": statistics.stdev(d),
            "ci95_cluster_bootstrap": [lo, hi], "discordant_pairs": discordant,
            "mean_d_by_case": by_case, "n_by_case": n_case, "d": d}


def main():
    cohort = [json.loads(line) for line in open(os.path.join(EXT, "cohort.jsonl"))]
    p, m = per_threshold(PRIMARY, cohort), per_threshold(MECH, cohort)
    lo, hi = p["ci95_cluster_bootstrap"]
    target_met = p["mean_d"] > 0.05 and lo > 0
    tie = abs(p["mean_d"]) < 0.05 and -0.05 < lo and hi < 0.05
    verdict = "target met" if target_met else ("equivalent to zero within 0.05" if tie else
                                                "target missed")
    summary = {
        "primary": {"endpoint": "mean d at ~300 nodes, seeds 0-4 averaged per pair", "target": "mean d > 0.05 and 95% CI excludes 0",
                    "mean_d": p["mean_d"], "ci95": [lo, hi], "verdict": verdict,
                    "ci_excludes_0": lo > 0 or hi < 0,
                    "discordant_floor_met": p["discordant_pairs"] >= 20},
        "mechanism_check": {"mean_d_300": p["mean_d"], "mean_d_1000": m["mean_d"],
                            "gap_shrinks": m["mean_d"] < p["mean_d"]},
        "by_threshold": {"300": p, "1000": m},
    }
    with integrity.open_new(os.path.join(PKG, "results/extension-summary.json")) as f:
        json.dump(summary, f, indent=1)
    print(json.dumps({k: v for k, v in summary.items() if k != "by_threshold"}, indent=1))
    for k in ("300", "1000"):
        v = summary["by_threshold"][k]
        print(k, {x: v[x] for x in v if x != "d"})


if __name__ == "__main__":
    main()
