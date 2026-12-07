# Gap

## Demonstrated
Marks, Rager, Michaud, Belinkov, Bau and Mueller (ICLR 2025) build circuits over sparse autoencoder (SAE) features and SAE error terms in Pythia-70M-deduped and Gemma-2-2B. On four subject-verb agreement structures, a circuit is scored by faithfulness, (m(C) - m(empty)) / (m(M) - m(empty)), with every off-circuit node mean-ablated to position-specific means over the patch batch and the first third of layers left unablated. Fig. 3 reports that a few hundred feature nodes explain most of the Pythia-70M metric, while about 1500 neurons are needed to explain half of it. The assumption under every number is that the mean-ablated value is a neutral stand-in for "this node is absent".

## Reproducible here
The released code (MIT, commit 7fbd82b), data and Pythia-70M SAEs are public and the model runs on CPU. Not reproduced yet: the SAEs (2,552,707,038 bytes unpacked over 19 ae.pt pickle files) do not fit the shared cache, which stands at 14.79 GiB of its 15 GB cap, and pickle weights fall outside the safetensors-only rule. See FEASIBILITY.md.

## Weakness
On the agreement data the patch batch mixes singular and plural subjects (simple_test: 50 plural, 70 singular clean subjects out of 120). The per-position mean of an off-circuit feature that encodes number is therefore close to number-neutral. Mean ablation may hide off-circuit number information that a real counterfactual value would expose, so faithfulness could overstate how much of the behaviour the circuit carries alone. The paper offers resample and zero ablation as code options but reports faithfulness under mean ablation (footnote 2 and Fig. 3).

## Prior work
Not searched (quick depth). Within the paper, Sec. 3.2 and App. A describe the ablation choice; no reported comparison of donor number was found in the 15 of 36 pages read. Ablation-choice sensitivity in general is a known topic in causal interpretability; no specific later paper was checked.

## Outcomes
- Useful: faithfulness under opposite-number donors falls below faithfulness under same-number donors by more than the equivalence margin, with the gap tied to the donor's number.
- Tie: the paired difference sits inside the equivalence margin, which supports mean ablation as a fair stand-in on this task.
- Failure: the baseline cannot reproduce the paper's ordering on the development slice, or the inputs cannot be obtained under the storage and file-format rules.
