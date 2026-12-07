"""Independent validator for the extension run.

Reads only raw outputs (results/extension/*.jsonl, receipts), PROTOCOL.md rules and results/freeze.json.
Imports nothing from src/ or scripts/. Recomputes d_i, mean gap, cluster-bootstrap interval, discordant
count, faithfulness, per-case gaps and the mechanism check, compares them with results/extension-summary.json,
then plants corruptions in memory and confirms each one is rejected.

Usage: python3 validate/validate_extension.py [--out results/extension-validation.json] [--run-dir DIR]
"""
import argparse
import copy
import glob
import gzip
import hashlib
import json
import os
import random
import statistics

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THR = {"300": 0.009441, "1000": 0.001778}
SEEDS = range(5)
ARMS = ("full", "empty_mean", "mean", "donor_same", "donor_opposite")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load_jsonl(path):
    with open(path) as f:
        return [json.loads(x) for x in f if x.strip()]


def lemma(row):
    # Noun lemma = the subject noun of the singular member of the pair.
    singular_prefix = row["clean_prefix"] if row["case"] == "singular" else row["patch_prefix"]
    return singular_prefix.split()[-1].lower()


def structure_checks(cohort, runs, key):
    """Return list of (name, ok, detail) for one threshold's 5 seed files."""
    out = []
    n = len(cohort)
    for s, rows in runs.items():
        idx = [r["i"] for r in rows]
        out.append((f"T{key} seed{s}: rows are pairs 0..{n - 1} in order", idx == list(range(n)), f"{len(rows)} rows"))
        out.append((f"T{key} seed{s}: case matches cohort", all(r["case"] == cohort[r["i"]]["case"] for r in rows), ""))
        out.append((f"T{key} seed{s}: seed and threshold fields", all(r["seed"] == s and abs(r["threshold"] - THR[key]) < 1e-12
                                                                   and r["start_layer"] == 2 for r in rows), ""))
    # full and empty arms do not use donors, so they must be identical across seeds
    for arm in ("full", "empty_mean", "mean"):
        base = [r[arm] for r in runs[0]]
        same = all(max(abs(a - b) for a, b in zip(base, [r[arm] for r in runs[s]])) < 1e-4 for s in SEEDS)
        out.append((f"T{key}: arm {arm} identical across seeds (no donor input)", same, ""))
    return out


def compute(cohort, runs):
    n = len(cohort)
    denom = {}
    for s in SEEDS:
        rows = runs[s]
        denom[s] = statistics.fmean(r["full"] for r in rows) - statistics.fmean(r["empty_mean"] for r in rows)
    d = []
    for i in range(n):
        d.append(statistics.fmean((runs[s][i]["donor_same"] - runs[s][i]["donor_opposite"]) / denom[s] for s in SEEDS))
    mean_metric = {a: statistics.fmean(statistics.fmean(r[a] for r in runs[s]) for s in SEEDS) for a in ARMS}
    den = mean_metric["full"] - mean_metric["empty_mean"]
    faith = {a: (mean_metric[a] - mean_metric["empty_mean"]) / den for a in ("mean", "donor_same", "donor_opposite")}
    disc = 0
    for i in range(n):
        ms = statistics.fmean(runs[s][i]["donor_same"] for s in SEEDS)
        mo = statistics.fmean(runs[s][i]["donor_opposite"] for s in SEEDS)
        mm = statistics.fmean(runs[s][i]["mean"] for s in SEEDS)
        if (ms - mm) * (mo - mm) < 0:
            disc += 1
    clusters = {}
    for i, row in enumerate(cohort):
        clusters.setdefault(lemma(row), []).append(i)
    keys = sorted(clusters)
    rng = random.Random(0)
    boots = []
    for _ in range(10000):
        pick = [i for k in (rng.choice(keys) for _ in keys) for i in clusters[k]]
        boots.append(statistics.fmean(d[i] for i in pick))
    boots.sort()
    ci = [boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots)) - 1]]
    by_case = {}
    for c in ("singular", "plural"):
        v = [d[i] for i in range(n) if cohort[i]["case"] == c]
        by_case[c] = (statistics.fmean(v), len(v))
    return {"d": d, "mean_d": statistics.fmean(d), "sd_d": statistics.stdev(d), "ci": ci, "discordant": disc,
            "n_lemmas": len(keys), "faith": faith, "mean_metric": mean_metric, "by_case": by_case,
            "n_nodes": runs[0][0]["n_nodes"]}


def verdict(res):
    return res["mean_d"] > 0.05 and res["ci"][0] > 0


def compare(res, rep, key):
    """Compare recomputed numbers with the reported summary block."""
    c = []
    c.append((f"T{key}: per-pair d within 1e-4 (97 pairs)", len(rep["d"]) == len(res["d"]) and
              max(abs(a - b) for a, b in zip(res["d"], rep["d"])) < 1e-4, f"n={len(res['d'])}"))
    c.append((f"T{key}: mean d within 1e-6", abs(res["mean_d"] - rep["mean_d"]) < 1e-6,
              f"recomputed {res['mean_d']:.6f}, reported {rep['mean_d']:.6f}"))
    c.append((f"T{key}: SD d within 1e-6", abs(res["sd_d"] - rep["sd_d"]) < 1e-6, f"{res['sd_d']:.6f}"))
    c.append((f"T{key}: n_pairs", rep["n_pairs"] == len(res["d"]), str(rep["n_pairs"])))
    c.append((f"T{key}: n_nodes", rep["n_nodes"] == res["n_nodes"], str(res["n_nodes"])))
    c.append((f"T{key}: n_lemmas", rep["n_lemmas"] == res["n_lemmas"], str(res["n_lemmas"])))
    c.append((f"T{key}: discordant pairs", rep["discordant_pairs"] == res["discordant"], str(res["discordant"])))
    for a in res["faith"]:
        c.append((f"T{key}: faithfulness {a} within 1e-6", abs(res["faith"][a] - rep["faithfulness"][a]) < 1e-6,
                  f"{res['faith'][a]:.6f}"))
    for cs, (m, k) in res["by_case"].items():
        c.append((f"T{key}: {cs} gap and count", abs(m - rep["mean_d_by_case"][cs]) < 1e-6 and k == rep["n_by_case"][cs],
                  f"{m:.6f}, n={k}"))
    # bootstrap RNG is independent of the producer's, so compare with a Monte Carlo tolerance
    lo, hi = rep["ci95_cluster_bootstrap"]
    c.append((f"T{key}: cluster-bootstrap CI within 0.01 of reported", abs(res["ci"][0] - lo) < 0.01 and abs(res["ci"][1] - hi) < 0.01,
              f"recomputed [{res['ci'][0]:.4f}, {res['ci'][1]:.4f}], reported [{lo:.4f}, {hi:.4f}]"))
    return c


def load_run(run_dir, key):
    return {s: load_jsonl(os.path.join(run_dir, f"seed{s}-T{THR[key]}.jsonl")) for s in SEEDS}


def evaluate(cohort, runs_by_key, summary):
    checks = []
    results = {}
    for key, runs in runs_by_key.items():
        checks += structure_checks(cohort, runs, key)
        results[key] = compute(cohort, runs)
        checks += compare(results[key], summary["by_threshold"][key], key)
    p = summary["primary"]
    checks.append(("primary verdict matches", verdict(results["300"]) == (p["verdict"] == "target met"), p["verdict"]))
    checks.append(("discordant floor (>= 20) matches", (results["300"]["discordant"] >= 20) == p["discordant_floor_met"], ""))
    shrink = results["1000"]["mean_d"] < results["300"]["mean_d"]
    checks.append(("mechanism check matches", shrink == summary["mechanism_check"]["gap_shrinks"],
                   f"{results['1000']['mean_d']:.4f} < {results['300']['mean_d']:.4f}"))
    return checks, results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/extension-validation.json")
    args = ap.parse_args()
    ext = os.path.join(PKG, "results/extension")
    cohort_path = os.path.join(ext, "cohort.jsonl")
    cohort = load_jsonl(cohort_path)
    summary = json.load(open(os.path.join(PKG, "results/extension-summary.json")))
    runs = {k: load_run(ext, k) for k in THR}
    checks, results = evaluate(cohort, runs, summary)

    # cohort size rule, splits, hashes
    test = load_jsonl(os.path.join(os.path.dirname(os.path.dirname(PKG)), "cache/repos/feature-circuits/data/simple_test.json"))
    train = load_jsonl(os.path.join(os.path.dirname(os.path.dirname(PKG)), "cache/repos/feature-circuits/data/simple_train.json"))
    tkey = lambda r: (r["clean_prefix"], r["patch_prefix"], r["clean_answer"], r["patch_answer"])
    test_keys = {tkey(r) for r in test}
    checks.append(("cohort rows all come from simple_test", all(tkey(r) in test_keys for r in cohort), f"{len(cohort)} of {len(test)}"))
    checks.append(("cohort keeps simple_test order", [tkey(r) for r in cohort] == [tkey(r) for r in test if tkey(r) in {tkey(c) for c in cohort}][:len(cohort)], ""))
    checks.append(("cohort size at most 120", len(cohort) <= 120, str(len(cohort))))
    # PROTOCOL.md defines the split by file (simple_test vs simple_train); the upstream files are templated and
    # share exact strings, so the string overlap is recorded as an observation, not a split violation.
    ck = {tkey(r) for r in cohort}
    observations = [{"name": "cohort pairs whose exact strings also occur in simple_train",
                     "count": sum(tkey(r) in {tkey(x) for x in train} for r in cohort), "of": len(cohort)},
                    {"name": "cohort pairs whose exact strings occur in simple_train rows 1 to 200 (discovery and dev slice)",
                     "count": sum(tkey(r) in {tkey(x) for x in train[:200]} for r in cohort), "of": len(cohort)},
                    {"name": "unique pairs in simple_test", "count": len({tkey(r) for r in test}), "of": len(test)},
                    {"name": "unique pairs in cohort", "count": len(ck), "of": len(cohort)}]
    freeze = json.load(open(os.path.join(PKG, "results/freeze.json")))
    seal_ok = all(sha(os.path.join(PKG, f)) == h for f, h in freeze["files"].items())
    checks.append(("sealed files match results/freeze.json", seal_ok, f"{len(freeze['files'])} files"))
    rc_ok, inp_ok = True, True
    receipts = sorted(glob.glob(os.path.join(ext, "receipts", "*.json.gz")))
    for rp in receipts:
        rec = json.loads(gzip.open(rp).read())
        rc_ok &= rec["returncode"] == 0
        inp_ok &= all(sha(p) == h for p, h in rec["input_sha256"].items() if os.path.exists(p))
    checks.append(("10 receipts, all exit 0", len(receipts) == 10 and rc_ok, f"{len(receipts)} receipts"))
    checks.append(("receipt input hashes match current cohort and nodes files", inp_ok, ""))

    # planted corruptions, each must make at least one check fail
    def rejected(mutate):
        c2, r2 = copy.deepcopy(cohort), copy.deepcopy(runs)
        mutate(c2, r2)
        ch, _ = evaluate(c2, r2, summary)
        return not all(x[1] for x in ch)

    def reorder(c, r):
        r["300"][2][0], r["300"][2][1] = r["300"][2][1], r["300"][2][0]

    def score(c, r):
        r["300"][1][5]["donor_opposite"] += 0.05

    def membership(c, r):
        for s in SEEDS:
            r["300"][s].pop()
            r["1000"][s].pop()
        c.pop()

    def label(c, r):
        c[3]["case"] = "plural" if c[3]["case"] == "singular" else "singular"

    def swap(c, r):
        for s in SEEDS:
            x = r["300"][s][7]
            x["donor_same"], x["donor_opposite"] = x["donor_opposite"], x["donor_same"]

    corr = [{"name": n, "rejected": rejected(f)} for n, f in
            [("reorder two rows in seed 2", reorder), ("score change +0.05 on one row", score),
             ("drop last cohort pair (membership change)", membership), ("flip case label of pair 3", label),
             ("swap donor arms on pair 7", swap)]]

    passed = all(x[1] for x in checks) and all(c["rejected"] for c in corr)
    inputs = {os.path.relpath(p, PKG): sha(p) for p in
              [cohort_path, os.path.join(PKG, "results/extension-summary.json")] +
              sorted(glob.glob(os.path.join(ext, "seed*.jsonl")))}
    r300 = results["300"]
    rec = {"validator": "validate/validate_extension.py", "inputs": inputs, "passed": passed,
           "checks": [{"name": n, "ok": bool(o), "detail": d} for n, o, d in checks],
           "corruption_tests": corr, "observations": observations,
           "recomputed": {"primary_endpoint": r300["mean_d"], "ci95": r300["ci"], "sd_d": r300["sd_d"],
                          "n_pairs": len(r300["d"]), "discordant_pairs": r300["discordant"],
                          "mean_d_1000": results["1000"]["mean_d"]}}
    out = os.path.join(PKG, args.out)
    if os.path.exists(out):
        raise SystemExit(f"refusing to overwrite {out}")
    with open(out, "w") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({"passed": passed, "failed": [n for n, o, _ in checks if not o], "corruptions": corr, "observations": observations}, indent=1))


if __name__ == "__main__":
    main()
