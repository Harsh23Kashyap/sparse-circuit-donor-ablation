# Substance

## What an expert learns
In Pythia-70M simple agreement, a 303-node sparse feature circuit scores 0.928 faithfulness when off-circuit nodes take values from a same-number donor but 0.674 from an opposite-number donor (gap 0.254, 95% interval 0.221 to 0.283, 97 pairs), so the mixed-number mean in mean ablation hides number information outside the circuit; the gap falls to 0.091 at 1013 nodes.

## Strongest objection
An opposite-number donor is not a neutral "absent" value either: it injects a wrong-number signal, so the drop may measure how much off-circuit nodes can be pushed toward the wrong answer rather than how much the circuit depends on them. The data is also templated (90 of 97 test pairs appear word for word in the training file), only one structure was tested, and circuit discovery ran on a port of upstream circuit.py that was never compared with upstream output.

## Auditor verdict
Accept (auditor, 2026-12-02). The finding is a measured, independently validated and rerun difference (97 pairs, 17 lemma clusters, CI excludes 0) with a stated control and a mechanism check that moved in the predicted direction. It is narrow: one task structure, templated strings, and an untested discovery port, all stated in FINDINGS.md. Not thin for a quick-depth package.
