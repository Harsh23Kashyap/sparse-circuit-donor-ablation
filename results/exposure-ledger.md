# Exposure ledger

Data seen before the seal, 2026-12-02:
- simple_test.json: case labels counted (50 plural, 70 singular of 120). No model outputs on it.
- simple_train.json: first rows read for format. No model outputs on it.
- No model outputs exist on any split.

Development runs after the seal, 2026-12-02:
- simple_train rows 1 to 100: model gradients for circuit discovery (90 pairs after the filter).
- simple_train rows 101 to 200: all five arms (full, empty, mean, same-number donor, opposite-number donor) at three thresholds, seeds 0 to 4, 83 pairs after the filter. The donor-gap values on this slice were seen before the evaluation run.
- simple_test.json: still no model outputs.

Evaluation run, 2026-12-02 (after AMENDMENT-1.md):
- simple_test.json: 97 of 120 pairs kept by the upstream filter; all five arms at 303 and 1013 nodes, seeds 0 to 4. First outputs kept in results/extension/.
