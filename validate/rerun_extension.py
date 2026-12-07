"""Clean rerun of every extension arm into results/rerun/, then comparison by PROTOCOL.md Rerun tolerance.

Same locked environment (environment/.venv, no rebuild). Bytecode writing off (PYTHONDONTWRITEBYTECODE=1,
-B), Hugging Face offline with no telemetry, a fresh empty torch and HF cache dir per call. The cohort file
from the first run is the input (the rerun does not re-filter). 10 calls of src/donor_ablation.py as
subprocesses: seeds 0 to 4 at thresholds 0.009441 and 0.001778, start layer 2. All five arms (full,
empty, mean-ablation control, same donor, opposite donor) come from each call.
Tolerance: every per-pair metric within 1e-4 absolute; mean gap within 0.005.
"""
import json
import os
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import validate_extension as v  # noqa: E402  (validator code, not producer code)

PKG = v.PKG
ROOT = os.path.dirname(os.path.dirname(PKG))
MODEL = os.path.join(ROOT, "cache/models/EleutherAI/pythia-70m-deduped@e93a9faa9c77e5d09219f6c868bfc7a1bd65593c")
SAES = os.path.join(ROOT, "cache/models/saprmarks-pythia-70m-deduped-saes-st")
NODES = os.path.join(PKG, "results/dev/nodes.safetensors")
COHORT = os.path.join(PKG, "results/extension/cohort.jsonl")
PY = os.path.join(PKG, "environment/.venv/bin/python")
OUT = os.path.join(PKG, "results/rerun")
FIRST = os.path.join(PKG, "results/extension")
METRICS = ("full", "empty_mean", "mean", "donor_same", "donor_opposite")


def main():
    if os.path.exists(OUT):
        raise SystemExit(f"refusing to reuse {OUT}")
    os.makedirs(OUT)
    commands, log = [], []
    for key, thr in v.THR.items():
        for s in v.SEEDS:
            out = os.path.join(OUT, f"seed{s}-T{thr}.jsonl")
            cmd = [PY, "-B", os.path.join(PKG, "src/donor_ablation.py"), "--model_dir", MODEL, "--sae_dir", SAES,
                   "--nodes", NODES, "--data", COHORT, "--threshold", str(thr), "--start_layer", "2",
                   "--seed", str(s), "--out", out]
            with tempfile.TemporaryDirectory() as tmp:
                env = {"PATH": "/usr/bin:/bin", "HOME": tmp, "PYTHONDONTWRITEBYTECODE": "1", "HF_HUB_OFFLINE": "1",
                       "TRANSFORMERS_OFFLINE": "1", "HF_HOME": os.path.join(tmp, "hf"), "TORCH_HOME": os.path.join(tmp, "torch"),
                       "HF_HUB_DISABLE_TELEMETRY": "1", "XDG_CACHE_HOME": os.path.join(tmp, "cache")}
                t0 = time.time()
                p = subprocess.run(cmd, cwd=PKG, env=env, capture_output=True, text=True, timeout=1800)
            log.append({"threshold": thr, "seed": s, "returncode": p.returncode, "seconds": round(time.time() - t0, 2),
                        "stderr_tail": p.stderr[-400:]})
            commands.append(" ".join(os.path.relpath(c, PKG) if c.startswith(PKG) else c for c in cmd))
            if p.returncode != 0:
                break
    with open(os.path.join(OUT, "calls.json"), "w") as f:
        json.dump(log, f, indent=1)

    diffs, compared, max_abs = [], [], 0.0
    ok_calls = all(x["returncode"] == 0 for x in log) and len(log) == 10
    gaps = {}
    if ok_calls:
        cohort = v.load_jsonl(COHORT)
        for key in v.THR:
            a, b = v.load_run(FIRST, key), v.load_run(OUT, key)
            for s in v.SEEDS:
                compared.append(f"T{v.THR[key]}/seed{s}: {'/'.join(METRICS)} per pair")
                if len(a[s]) != len(b[s]):
                    diffs.append({"where": f"T{key} seed{s}", "what": "row count", "first": len(a[s]), "rerun": len(b[s])})
                    continue
                for ra, rb in zip(a[s], b[s]):
                    for m in METRICS:
                        e = abs(ra[m] - rb[m])
                        max_abs = max(max_abs, e)
                        if e > 1e-4:
                            diffs.append({"where": f"T{key} seed{s} pair {ra['i']}", "what": m, "first": ra[m], "rerun": rb[m]})
                    for f_ in ("i", "case", "n_nodes"):
                        if ra[f_] != rb[f_]:
                            diffs.append({"where": f"T{key} seed{s} pair {ra['i']}", "what": f_, "first": ra[f_], "rerun": rb[f_]})
            ga, gb = v.compute(cohort, a)["mean_d"], v.compute(cohort, b)["mean_d"]
            gaps[key] = {"first": ga, "rerun": gb, "abs_diff": abs(ga - gb)}
            compared.append(f"mean gap at T{v.THR[key]}")
            if abs(ga - gb) > 0.005:
                diffs.append({"where": f"T{key}", "what": "mean gap", "first": ga, "rerun": gb})
    else:
        diffs.append({"where": "calls", "what": "a call failed or did not run", "first": None, "rerun": log[-1]})

    rec = {"label": "clean rerun",
           "environment": "same locked environment/.venv (uv.lock, no rebuild); python -B and PYTHONDONTWRITEBYTECODE=1; "
                          "HF offline, fresh empty HOME, HF_HOME, TORCH_HOME and XDG_CACHE_HOME per call; minimal PATH",
           "commands": commands, "output_dir": "results/rerun",
           "compared": compared, "excluded_fields": ["wall time (receipts and calls.json seconds)"],
           "tolerances": {"per_pair_metric_abs": 1e-4, "mean_gap_abs": 0.005},
           "max_per_pair_abs_diff": max_abs, "mean_gap": gaps,
           "matched": ok_calls and not diffs, "differences": diffs[:50], "n_differences": len(diffs)}
    path = os.path.join(PKG, "results/rerun.json")
    if os.path.exists(path):
        raise SystemExit("refusing to overwrite results/rerun.json")
    with open(path, "w") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({"matched": rec["matched"], "max_abs": max_abs, "gaps": gaps, "n_diff": len(diffs)}, indent=1))


if __name__ == "__main__":
    main()
