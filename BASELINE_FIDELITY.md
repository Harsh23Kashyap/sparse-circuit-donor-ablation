# Baseline fidelity

Written 2026-12-02 before any baseline run.

## Reported
Marks et al. (ICLR 2025), Fig. 3 (Pythia-70M row) and page 6 text. Faithfulness under mean ablation, start layer 2, on held-out test pairs, averaged over structures. Read from the figure: the feature circuit passes 0.8 by a few hundred nodes and is near 0.9 at 1500 nodes; the neuron circuit is near 0.5 at 1500 nodes. Text: "the majority of performance in Pythia-70M ... is explained by only 100 ... nodes". No released circuits, logs or faithfulness outputs were found in the repo at 7fbd82b, so this is a small rerun, not a released-output replay.

## Ours
- Structure: simple only (the paper averages four).
- Discovery: upstream circuit.py, 100 simple_train pairs, integrated gradients N = 10, --nodes_only, --device cpu.
- Evaluation: development slice only, simple_train pairs 101 to 200 (not used for discovery), mean ablation, start layer 2, node thresholds giving roughly 100, 300 and 1000 feature nodes.
- Neuron comparison: not run at quick depth; the ordering checked is "faithfulness rises with node count and exceeds 0.5 by about 100 feature nodes".

## Tolerance
Stated before running. Pass if faithfulness at roughly 100 feature nodes is at least 0.5 and faithfulness at roughly 1000 nodes is at least 0.7 and not lower than at 100 nodes. The 0.1 slack below the figure reading allows for one structure instead of four and a 100-pair slice.

## Verdict
Within tolerance (actual local execution, 2026-12-02). Mean ablation, start layer 2, 83 development pairs (simple_train rows 101 to 200 after the upstream filter), circuit from 90 discovery pairs (rows 1 to 100). Faithfulness, identical across seeds 0 to 4 because the mean arm has no random draw:

| Feature plus error nodes (layers 2 to 5) | Threshold | Faithfulness, mean ablation |
|---|---|---|
| 98 | 0.047315 | 0.736 |
| 303 | 0.009441 | 0.918 |
| 1013 | 0.001778 | 0.951 |

Tolerance checks: 0.736 at about 100 nodes is at least 0.5; 0.951 at about 1000 nodes is at least 0.7 and above the 100-node value. The ordering the paper reports (faithfulness rises with node count, most of it by about 100 nodes) holds on this slice.

Departures from "Ours", recorded in AMENDMENT-1.md: discovery used scripts/discover_nodes.py, a port of upstream circuit.py, because upstream reads and writes pickles; the baseline used the mean arm of src/donor_ablation.py instead of upstream ablation.py, for the same reason; node counts include error nodes. Neuron circuits were not run.

Per-pair spread of the donor gap d (seeds averaged within pair, 83 pairs, results/dev/dev-summary.json): SD 0.077 at 1013 nodes, 0.152 at 303 nodes (primary), 0.361 at 98 nodes. The primary SD of 0.152 is under the 0.195 resolution bound in PROTOCOL.md, so the sealed design can resolve its endpoint and no design change was made. Logs: results/dev/discover.log, results/dev/baseline.log; no gzip receipts were written for these development runs.
