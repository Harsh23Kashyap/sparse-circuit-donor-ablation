# Findings

Study of "Sparse Feature Circuits" (Marks, Rager, Michaud, Belinkov, Bau, Mueller, ICLR 2025), Pythia-70M-deduped, simple subject-verb agreement only. All numbers come from local runs on 2026-12-02. Plan: PROTOCOL.md (sealed) and AMENDMENT-1.md.

## Primary result
At the primary 303-node circuit (feature plus error nodes, layers 2 to 5), replacing off-circuit nodes with values from an opposite-number donor lowered faithfulness compared with a same-number donor. The mean per-pair gap d was 0.254 faithfulness units over 97 of 97 cohort pairs, with a 95% lemma-cluster bootstrap interval of 0.221 to 0.283 (17 lemmas, 10000 resamples). The sealed target was a mean gap above 0.05 with the interval excluding 0, so the target was met. SD of d was 0.128, under the 0.195 resolution bound. 66 of 97 pairs were discordant, above the floor of 20.

Faithfulness per arm at 303 nodes, 97 pairs, seeds 0 to 4:
- Mean ablation (the paper's control): 0.900
- Same-number donor: 0.928
- Opposite-number donor: 0.674

## Control
Mean ablation, the paper's own evaluation, ran on the same pairs, circuit, thresholds and start layer. It scored 0.900 at 303 nodes and 0.960 at 1013 nodes. Its value sits between the two donor arms at both sizes. This is a difference in setup, not a contradiction of the paper. The mean-ablation baseline follows the paper's pattern here; the circuit's score drops most when off-circuit nodes carry the wrong number.

## Mechanism check
Under number leakage the gap should shrink as the circuit grows. At 1013 nodes the mean gap was 0.091 (95% interval 0.078 to 0.102, 97 pairs), smaller than 0.254 at 303 nodes, so the check passed. Faithfulness at 1013 nodes: same-number donor 0.973, opposite-number donor 0.882.

Per case at 303 nodes: singular 0.248 (55 pairs), plural 0.261 (42 pairs).

## Baseline
On the development slice (83 pairs from simple_train rows 101 to 200, circuit found on 90 pairs from rows 1 to 100), mean-ablation faithfulness was 0.736 at 98 nodes, 0.918 at 303 and 0.951 at 1013. This was within the tolerance stated before running and follows the ordering in the paper's Fig. 3: faithfulness rises with node count.

## Validation and rerun
An independent validator that does not import src/ recomputed every per-pair gap, the interval, the faithfulness of each arm and the mechanism check from the raw outputs, and rejected 5 of 5 planted corruptions. A clean rerun of all 10 calls in a fresh cache reproduced every per-pair metric with a maximum absolute difference of 0.0.

## What failed or departed from plan
- Upstream circuit.py and ablation.py read pickle files, which the package rules do not allow. Discovery ran on a plain-torch port (scripts/discover_nodes.py) and the baseline used the mean arm of the sealed runner. No test compares the port with upstream output (AMENDMENT-1.md).
- 23 of 120 simple_test pairs were dropped by the upstream length filter, leaving 97.
- The development runs kept time logs but no gzip receipts.

## Limits
- The data is templated. simple_test has 85 unique pairs of 120 and the cohort has 69 unique of 97. 90 of 97 cohort pairs also occur word for word in simple_train, and 70 of 97 occur in rows 1 to 200, which fed discovery and the development slice. The split follows the files as the plan states, but the evaluation is not on unseen strings.
- One structure (simple), one model (Pythia-70M-deduped), one discovery run. The paper averages four structures and also studies Gemma-2-2B.
- 17 lemma clusters set the interval; a different lemma set could move it.
- Node counts include error nodes, so they are not directly the paper's feature-node counts.
- The gap shows that off-circuit nodes carry number information that a mean hides. It does not show which features carry it.

## Unrun
- Neuron circuits and the other three agreement structures: not run at quick depth.
- A comparison of scripts/discover_nodes.py with upstream circuit.py output: not run, because upstream needs the pickle files.
- The lemma-cluster bootstrap on the development slice.
- Gemma-2-2B: not attempted.
