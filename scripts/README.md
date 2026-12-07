# scripts

- `hash_sae_pickles.py`, `convert_saes.py`: hash the upstream SAE files, load them with `weights_only=True`, write safetensors to the shared cache and check every tensor.
- `discover_nodes.py`: plain-torch port of the upstream circuit discovery (AMENDMENT-1.md).
- `dev_summary.py`: development-slice baseline summary.
- `run_extension.py`: builds the 97-pair cohort and makes the 10 sealed-runner calls, one receipt each.
- `analyze_extension.py`: primary endpoint, lemma-cluster bootstrap and mechanism check, into results/extension-summary.json.
