# Protocol: does mean ablation hide off-circuit number information in sparse feature circuits?

## Status at registration
UNRUN; locally frozen on 2026-12-02. The baseline is also unrun (BASELINE_FIDELITY.md), and the extension may start only after that verdict is filled and passes.

## Question
In Pythia-70M-deduped on simple subject-verb agreement, does the faithfulness of a fixed sparse feature circuit depend on the grammatical number carried by the values used to ablate off-circuit nodes?

## Hypothesis
Off-circuit features that encode number are neutralised by the mixed-number mean in the paper's mean ablation. Replacing off-circuit nodes with a donor's patch-run values whose subject number is opposite to the clean subject lowers the clean-minus-patch logit difference m(C) relative to a donor with matching number.

## Data
feature-circuits at commit 7fbd82b: simple_train.json (480 pairs) for discovery and the development slice, simple_test.json (120 pairs) for evaluation. Model EleutherAI/pythia-70m-deduped at e93a9faa9c77e5d09219f6c868bfc7a1bd65593c. SAEs from saprmarks/pythia-70m-deduped-saes as safetensors (route open, FEASIBILITY.md).

## Evaluation cohort
Rule fixed now: every simple_test pair that survives the upstream min-length filter, up to 120 pairs; the surviving count is recorded at run time. Discovery uses simple_train pairs 1 to 100; the development slice is simple_train pairs 101 to 200. No simple_test outputs are produced before the extension run.

## Methods
1. Circuit discovery with upstream circuit.py (integrated gradients, N = 10, --nodes_only, aggregation none, --device cpu) on the 100 discovery pairs; node effects written to safetensors.
2. Thresholds chosen on the development slice so the circuit has about 300 feature and error nodes (primary) and about 1000 (mechanism check), at start layer 2.
3. src/donor_ablation.py on the evaluation cohort with seeds 0 to 4. Arms per pair: full model, empty circuit under mean ablation, circuit under mean ablation, circuit with same-number donor, circuit with opposite-number donor. Donor j for pair i is drawn uniformly from pairs j != i whose patch subject has the same (or opposite) number as the clean subject of i.

## Control
Mean ablation as in the paper (per-position mean over the patch batch), run on the same pairs, circuit, thresholds and start layer; it is the paper's own evaluation and uses the same information as the donor arms.

## Primary endpoint
Per-pair gap d_i = (m_same,i - m_opp,i) / (mean m(M) - mean m(empty)), averaged over the 5 donor seeds, at the ~300-node threshold. Target: mean gap above 0.05 faithfulness units with the 95% interval excluding 0.

## Analysis plan
- Independent unit: the test pair; seeds are averaged within pair before testing, so there is one value per pair.
- Clustering: pairs that share a noun lemma form a cluster; the interval is a cluster bootstrap over lemmas, 10000 resamples, seed 0.
- Minimum detectable effect: with n = 120 pairs, two-sided alpha 0.05 and power 0.8, the paired MDE is 0.256 SD of d (results/dev/power-check.txt). The precision floor is a 95% half-width of 0.05, so the design resolves the endpoint if SD of d is at most 0.195. If it is larger, the result is reported as inconclusive; the cohort is not enlarged after seeing data.
- Discordant-pair floor: at least 20 pairs must have opposite signs of (m_same,i - m_mean,i) and (m_opp,i - m_mean,i); below that, the donor arms are reported as not separating.
- Equivalence margin for a tie: |mean gap| under 0.05 with the 95% interval inside plus or minus 0.05.
- Inconclusive: the interval crosses 0.05 or -0.05 without lying inside the margin.
- Mechanism check: under number leakage the gap shrinks as the circuit grows; the mean gap at ~1000 nodes must be smaller than at ~300 nodes. If it is not, the leakage reading is rejected even when the primary endpoint passes.

## Secondary measures
Faithfulness of each arm at both thresholds; per-case (singular, plural) gaps; wall time per arm.

## Costs
Not measured. Five forward-pass arms on at most 120 short prompts per seed and threshold, so 50 passes of Pythia-70M with 18 hooked submodules; expected minutes on CPU, recorded in run receipts.

## Rerun tolerance
A clean rerun with the same seeds must reproduce each per-pair metric within 1e-4 absolute and the mean gap within 0.005.

## Failure handling
Failed attempts keep their logs and receipts. A runner refuses to start when the seal is missing or changed and refuses to overwrite an output. Any change after the seal goes in AMENDMENT-<n>.md with a new run directory.

## Validation scope
An independent check recomputes d_i, the interval and the mechanism check from the raw JSONL and this file, without importing src/. It does not re-derive the circuit.

## Unrun
- SAE and model download plus conversion (blocked, FEASIBILITY.md).
- Circuit discovery: `cd cache/repos/feature-circuits && python circuit.py --model pythia-70m-deduped --dataset simple_train --num_examples 100 --batch_size 10 --aggregation none --nodes_only --device cpu`, run through `python3 -m prt heavy --`.
- Baseline faithfulness on the development slice: `python ablation.py --model pythia-70m-deduped --circuit <circuit file> --data simple_train --examples 100 --threshold <T> --start_layer 2 --ablation mean --device cpu`.
- Extension: `environment/.venv/bin/python src/donor_ablation.py --model_dir <model> --sae_dir <saes> --nodes <nodes.safetensors> --data <simple_test.json> --threshold <T> --start_layer 2 --seed <s> --out results/extension/seed<s>-T<T>.jsonl`.
