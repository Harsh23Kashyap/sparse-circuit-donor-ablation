# Amendment 1

Written 2026-12-02, after the development-slice baseline and before any evaluation run. PROTOCOL.md and results/freeze.json are unchanged; this file records where the work departs from them. No simple_test pair has been run through the model.

## What changed
1. Circuit discovery. PROTOCOL.md Methods step 1 names upstream circuit.py. That script loads the released ae.pt pickles and saves a .pt pickle, which the package's file-format rule does not allow. Discovery instead ran scripts/discover_nodes.py, a plain-torch port of circuit.py --nodes_only --aggregation none (integrated gradients, 10 steps, per-submodule, features [pos, d] and errors contracted to [pos, 1], effects averaged over pairs). It reads the converted safetensors SAEs and writes results/dev/nodes.safetensors. The port has no test that compares it against upstream output.
2. Pair counts after the upstream filter. The same one-token, equal-length, minimum-length filter as upstream was applied. Discovery kept 90 of simple_train rows 1 to 100; the development slice kept 83 of rows 101 to 200 (results/dev/dev-slice.jsonl).
3. Baseline runner. The Unrun section names upstream ablation.py for the baseline. That script also loads pickles. The baseline instead used the "mean" arm of the sealed runner src/donor_ablation.py, which is the paper's per-position mean ablation over the patch batch, at start layer 2, on the 83 development pairs.
4. Node counts include error nodes. Thresholds were picked by scripts/dev_summary.py so that feature plus error nodes at layers 2 and above come to 98, 303 and 1013 (results/dev/thresholds.json: 0.047315, 0.009441, 0.001778). The ~300 primary threshold is 0.009441 and the ~1000 mechanism-check threshold is 0.001778.

## What did not change
Question, hypothesis, evaluation cohort rule, arms, control, primary endpoint, analysis plan, seeds 0 to 4, rerun tolerance and the sealed runner and test files.

## Endpoint resolution check
The sealed plan resolves the endpoint if SD of d is at most 0.195. On the development slice (83 pairs, 5 seeds averaged per pair, threshold 0.009441) SD of d is 0.152, which gives a normal-approximation 95% half-width of 0.027 at n = 120 and 0.030 at n = 100, both under the 0.05 floor. The lemma-cluster bootstrap may widen this; it was not run on the development slice. The design is kept as sealed.

## Receipts
The development runs kept time logs (results/dev/discover.log, results/dev/baseline.log) but no gzip receipts; the extension run must write them.
