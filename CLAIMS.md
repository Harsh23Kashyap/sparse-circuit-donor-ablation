# Claims

Every sentence and number for the site or the email. Machine copy: claims.json. Evidence paths are relative to the package.

| Id | Claim | Evidence | Label |
|---|---|---|---|
| C1 | At a 303-node circuit, an opposite-number donor lowered faithfulness by 0.254 compared with a same-number donor, across 97 test pairs (95% interval 0.221 to 0.283). | results/extension-summary.json primary; results/extension-validation.json recomputed | actual local execution, independently validated |
| C2 | Faithfulness at 303 nodes: 0.900 under mean ablation, 0.928 with a same-number donor, 0.674 with an opposite-number donor. | results/extension-summary.json by_threshold 300 faithfulness | actual local execution, independently validated |
| C3 | At 1013 nodes the gap shrank to 0.091 (95% interval 0.078 to 0.102), as number leakage predicts. | results/extension-summary.json mechanism_check and by_threshold 1000 | actual local execution, independently validated |
| C4 | Mean ablation scored 0.960 at 1013 nodes; donors scored 0.973 (same number) and 0.882 (opposite number). | results/extension-summary.json by_threshold 1000 faithfulness | actual local execution, independently validated |
| C5 | 66 of 97 pairs were discordant, above the sealed floor of 20. | results/extension-summary.json by_threshold 300 discordant_pairs | actual local execution |
| C6 | Gap by case at 303 nodes: singular 0.248 (55 pairs), plural 0.261 (42 pairs). | results/extension-summary.json by_threshold 300 mean_d_by_case | actual local execution |
| C7 | Baseline on 83 development pairs: mean-ablation faithfulness 0.736 at 98 nodes, 0.918 at 303 and 0.951 at 1013, within the tolerance set before running. | BASELINE_FIDELITY.md Verdict; results/dev/dev-summary.json | actual local execution |
| C8 | An independent validator recomputed every per-pair gap and rejected 5 of 5 planted corruptions; a clean rerun of 10 of 10 calls matched with a maximum difference of 0.0. | results/extension-validation.json; results/rerun.json | actual local execution |
| C9 | 97 of 120 test pairs survived the upstream length filter. | results/extension/cohort.jsonl | actual local execution |
| C10 | The data is templated: 90 of 97 test pairs also appear word for word in the training file, 70 of 97 in the rows used for discovery and the development slice. | results/extension-validation.json observations | actual local execution, limit |
| C11 | The gap is measured over 17 noun-lemma clusters with 10000 bootstrap resamples. | results/extension-summary.json n_lemmas; PROTOCOL.md Analysis plan | actual local execution |
