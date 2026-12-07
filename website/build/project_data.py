"""Write public/data.json from validated results only. Fails if a validation did not pass or its input hash changed."""
import hashlib
import json
import os
import statistics

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
SEEDS = range(5)
THRESHOLDS = {"303": ("300", "T0.009441"), "1013": ("1000", "T0.001778")}
ARMS = ("full", "mean", "donor_same", "donor_opposite")


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def jsonl(rel):
    with open(os.path.join(PKG, rel)) as f:
        return [json.loads(x) for x in f if x.strip()]


def per_pair(tag):
    """Each arm in faithfulness units per pair: (m_arm - mean m_empty) / (mean m_full - mean m_empty) per seed, then averaged."""
    runs = {s: jsonl(f"results/extension/seed{s}-{tag}.jsonl") for s in SEEDS}
    n = len(runs[0])
    out = []
    for i in range(n):
        vals = {}
        for arm in ARMS:
            per_seed = []
            for s in SEEDS:
                rows = runs[s]
                empty = statistics.fmean(r["empty_mean"] for r in rows)
                den = statistics.fmean(r["full"] for r in rows) - empty
                per_seed.append((rows[i][arm] - empty) / den)
            vals[arm] = round(statistics.fmean(per_seed), 3)
        out.append(vals)
    return out


def build():
    validations = [f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json")]
    assert validations, "no validation results"
    for name in validations:
        rec = json.load(open(os.path.join(PKG, "results", name)))
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            assert sha256(os.path.join(PKG, rel)) == digest, f"{rel} changed after {name}"
    claims = json.load(open(os.path.join(PKG, "claims.json")))["claims"]
    summary = json.load(open(os.path.join(PKG, "results", "extension-summary.json")))
    cohort = jsonl("results/extension/cohort.jsonl")
    arms = {k: per_pair(tag) for k, (_, tag) in THRESHOLDS.items()}
    cases = []
    for i, row in enumerate(cohort):
        case = {"i": i, "case": row["case"], "clean": row["clean_prefix"] + row["clean_answer"],
                "patch": row["patch_prefix"] + row["patch_answer"]}
        for k, (key, _) in THRESHOLDS.items():
            case[k] = {**arms[k][i], "d": round(summary["by_threshold"][key]["d"][i], 3)}
        cases.append(case)
    data = {"schema": 1, "package_version": "1.0.0",
            "claims": [{k: c[k] for k in ("id", "text", "display_values")} for c in claims],
            "cases": cases,
            "source": {"summary_sha256": sha256(os.path.join(PKG, "results", "extension-summary.json")),
                       "cohort_sha256": sha256(os.path.join(PKG, "results", "extension", "cohort.jsonl"))}}
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    return data


def main():
    data = build()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
    print("wrote", os.path.relpath(OUT, PKG), len(data["cases"]), "cases")


if __name__ == "__main__":
    main()
