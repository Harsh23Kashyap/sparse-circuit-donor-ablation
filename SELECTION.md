# Paper selection


## Candidate 1: Sparse Feature Circuits: Discovering and Editing Interpretable Causal Graphs in Language Models

- Venue and year: ICLR 2025 (arXiv 2403.19647v3, 27 Mar 2025)
- Authors: Samuel Marks (Northeastern University), Can Rager (Independent), Eric J. Michaud (MIT), Yonatan Belinkov (Technion), David Bau (Northeastern University), Aaron Mueller (Northeastern University). Mueller is author 6 of 6 and a corresponding author (listed on page 1). The affiliation predates his BU appointment; his site confirms the Northeastern postdoc.
- Open access: https://arxiv.org/abs/2403.19647
- Code: https://github.com/saprmarks/feature-circuits, commit 7fbd82b895ae16294f4e6fc7bfc675d1d680d659. LICENSE file read: MIT, "Copyright (c) 2024 saprmarks".
- SAE library: dictionary_learning (https://github.com/saprmarks/dictionary_learning), LICENSE MIT per the GitHub API; also on PyPI as dictionary-learning 0.1.0.
- Data: subject-verb agreement pairs in the repo's data/ folder (MIT with the code), adapted from Finlayson et al. (2021). simple_train has 480 pairs, simple_test 120, nounpp_test 480, within_rc_test 2400, rc_test 26400.
- Model: EleutherAI/pythia-70m-deduped, Apache-2.0 per its Hugging Face card, revision e93a9faa9c77e5d09219f6c868bfc7a1bd65593c.
- SAEs: saprmarks/pythia-70m-deduped-saes, MIT per its Hugging Face card, one zip of 2,369,891,306 bytes.

Feasibility gate:
- Authorship: pass (verified on the PDF).
- Access: pass (arXiv, open).
- Artifact: pass. Pip code (requirements.txt: nnsight<0.4, torch, datasets, einops and others). No compile-from-source step.
- Data: pass. Public, in the repo.
- Compute fit: pass, estimated. Pythia-70M has 6 layers and d_model 512; the primary result (faithfulness and completeness against node threshold, Fig. 3, Pythia row) needs node effects only, from 100 training pairs with integrated gradients (N = 10), then forward passes with mean ablation on held-out pairs. On a 14-core CPU with 48 GB RAM this is estimated at under 15 minutes per run for the simple and across-PP structures, so under 30 minutes counting the clean rerun. The estimate is not measured yet. Edges are not needed for faithfulness.
- Scale: the paper's own Pythia-70M setting is the one reproduced, so no downscaling is needed for the effect to show.
- Risks recorded: the 2.37 GB SAE download goes to the shared cache; nnsight<0.4 has not been tested on this machine's Python; scripts default to `--device cuda:0` and need `--device cpu`; scripts/evaluate_circuit.sh passes `--num_examples` and `--dict_id`, which ablation.py does not define (it defines `--examples`), and appends `.json` to a name that ablation.py also suffixes. This was found by reading, not by running.
- Result: PASS.

Substance scores:
- Scientific value 26 of 30: a widely used method (534 citations in the screen record) for circuits over SAE features and errors, with a quantitative faithfulness metric.
- Centrality 22 of 25: last and corresponding author; the topic is the core of his lab's interpretability line.
- Headroom 15 of 20: open questions a small study can measure, such as how faithfulness depends on the 1/3 start-layer rule or on mean ablation versus other ablations.
- Scale invariance 14 of 15: the reported Pythia-70M result is the CPU-scale result.
- Application and fit 8 of 10: syntactic agreement and a faithfulness metric match the card's preferred profile.
- Total: 85 of 100.

## Candidate 2: Causal Analysis of Syntactic Agreement Mechanisms in Neural Language Models

- Venue and year: ACL 2021
- Paper: https://aclanthology.org/2021.acl-long.144/
- Code: https://github.com/mattf1n/lm-intervention. LICENSE file read: MIT, "Copyright (c) 2019 boknilev". Last push 2021-11-16. Ships a vendored `transformers_modified` folder, so dependency pins are old.
- Feasibility gate: not completed. Selection stops at the first candidate that passes.
- Substance scores: not scored, for the same reason.

## Chosen paper

Chosen paper: Sparse Feature Circuits (Marks, Rager, Michaud, Belinkov, Bau, Mueller; ICLR 2025). It was the first candidate checked and it passed every gate item: open MIT code and data installed with pip, a 70M-parameter open model, and a primary metric (faithfulness of the circuit on held-out pairs) that the paper reports at the same scale this laptop can run.
