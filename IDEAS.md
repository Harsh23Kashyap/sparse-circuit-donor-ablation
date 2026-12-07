# Ideas

## Candidates
1. Donor-number ablation: replace off-circuit nodes with a donor's patch-run values where the donor's patch subject has the same number as the clean subject, or the opposite number, and compare faithfulness with mean ablation. Needs forward passes only.
2. Start-layer rule: evaluate the same circuit with start layer 0, 1, 2 and 3, and split the drop by whether the test noun appears in the 100 discovery pairs, to test the paper's stated reason (train and test tokens differ) for ignoring the first third.
3. Error-node budget: count how much of faithfulness comes from residual-stream error nodes alone at matched node counts.

## Novelty check
Not searched (quick depth). The closest paper met in the reading is the source paper itself, which ships resample and zero ablation options in ablation.py but reports faithfulness under mean ablation. The second selection candidate, Finlayson, Mueller et al. (ACL 2021), studies agreement mechanisms with causal mediation over neurons, not SAE circuit faithfulness.

## Chosen hypothesis
Candidate 1. Mechanism: off-circuit features that carry grammatical number are neutralised by the mixed-number mean, so faithfulness under mean ablation counts their contribution as absent rather than as information the circuit fails to control. If that holds, a donor whose patch subject has the opposite number to the clean subject injects a conflicting number signal through the off-circuit nodes and lowers m(C), while a same-number donor does not.
Outcomes that can be told apart:
- Number leakage: m(C) under opposite-number donors is lower than under same-number donors by more than the margin, and mean ablation sits between them.
- Generic off-distribution cost: both donor arms are below mean ablation and do not differ from each other.
- Neutral ablation: all three arms agree within the margin.
