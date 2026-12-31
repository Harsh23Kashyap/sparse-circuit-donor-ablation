# Donor ablation on Sparse Feature Circuits

[Study website](https://harsh23kashyap.github.io/sparse-circuit-donor-ablation/)

An independent study of "Sparse Feature Circuits" (Marks, Rager, Michaud, Belinkov, Bau, Mueller, ICLR 2025; https://arxiv.org/abs/2403.19647) on Pythia-70M-deduped, simple subject-verb agreement only. Every number below comes from local runs on 2026-12-02.

## Question
The paper scores a circuit by mean-ablating every node outside it, and a mean carries no grammatical number. Do the off-circuit nodes carry number information that a mean hides? We test this by filling off-circuit nodes from a donor sentence of the same number or of the opposite number.

## Finding
- At the 303-node circuit (feature plus error nodes, layers 2 to 5), the opposite-number donor lowered faithfulness by a mean of 0.254 compared with the same-number donor, over 97 of 97 cohort pairs (95% lemma-cluster bootstrap interval 0.221 to 0.283, 17 lemmas). The sealed target (mean gap above 0.05, interval excluding 0) was met.
- Control: mean ablation, the paper's evaluation, scored 0.900 on the same pairs and circuit, between the same-number donor (0.928) and the opposite-number donor (0.674).
- Mechanism check: at 1013 nodes the gap shrank to 0.091 (95% interval 0.078 to 0.102).
- This is a difference in ablation setup. It does not contradict the paper's mean-ablation result, which our baseline follows.

## What was reproduced, extended and built
- Reproduced: mean-ablation faithfulness on a development slice of 83 pairs: 0.736 at 98 nodes, 0.918 at 303 and 0.951 at 1013, within the tolerance set before running (BASELINE_FIDELITY.md).
- Extended and measured: the donor arms above, under a plan sealed before the evaluation run (PROTOCOL.md, AMENDMENT-1.md).
- The application: a static website that shows each of the 97 test pairs, the four faithfulness bars per pair at 303 or 1013 nodes, a strip chart of all 97 gaps, and a JSON export with provenance.

## Install and run
Python environment (needs uv; see environment/README.md):
```
cd environment && uv sync --frozen --python 3.11 && cd ..
environment/.venv/bin/python -m pytest -q tests
```
The model and the converted SAEs live outside the package (about 2.6 GB); codex-tasks.json has the download and check steps. Then:
```
environment/.venv/bin/python scripts/run_extension.py
environment/.venv/bin/python scripts/analyze_extension.py
python3 validate/validate_extension.py --out "$(mktemp -d)/validation.json"
environment/.venv/bin/python validate/rerun_extension.py
```
The runners refuse to overwrite earlier results, so a fresh run needs a fresh copy of results/.

Website:
```
cd website && npm ci && npm run build && npm run check && npm run preview
```

## Evidence labels
Each claim in CLAIMS.md and claims.json carries one label: "actual local execution", "actual local execution, independently validated", or "actual local execution, limit".

## Limits
- The data is templated. 90 of 97 test pairs also occur word for word in the training file, and 70 of 97 in the rows used for discovery and the development slice.
- One structure, one model, one discovery run. The paper averages four structures and also studies Gemma-2-2B.
- Discovery ran on a plain-torch port of the upstream code (scripts/discover_nodes.py), because the upstream path reads pickle files. No test compares the port with upstream output.
- Node counts include error nodes.
- The gap shows that off-circuit nodes carry number information. It does not show which features carry it.

## Licenses and credits
Our code is MIT (LICENSE). Data, model, SAE and code licenses are in DATA_AND_LICENSES.md and THIRD_PARTY_NOTICES.md.

Built by Harsh Kashyap.
An independent study of Sparse Feature Circuits; not affiliated with or endorsed by its authors.

## Running the scripts from this repository

The scripts import one helper module, prt.integrity (file hashes and run receipts), which is included in vendor/prt/. Run them from the repository root with PYTHONPATH=vendor, for example `PYTHONPATH=vendor python3 -B scripts/<script>.py`. Where a command above sets PYTHONPATH=../../toolkit, use PYTHONPATH=vendor instead.
