# Environment setup

Fresh machine with uv and Python 3.11:

    cd environment
    UV_CACHE_DIR=<shared cache>/uv uv sync --frozen --python 3.11
    .venv/bin/python -m pytest -q ../tests

Inputs, placed under the shared cache:
- Model: EleutherAI/pythia-70m-deduped at revision e93a9faa9c77e5d09219f6c868bfc7a1bd65593c (safetensors), in cache/models/EleutherAI/pythia-70m-deduped@e93a9faa9c77e5d09219f6c868bfc7a1bd65593c.
- SAEs: one <submodule>.safetensors per submodule (embed, attn_L, mlp_L, resid_L for L = 0 to 5) with keys encoder.weight, encoder.bias, decoder.weight, bias, in cache/models/saprmarks-pythia-70m-deduped-saes-st/. They come from saprmarks/pythia-70m-deduped-saes at revision 50a43446; run `python3 scripts/hash_sae_pickles.py results/dev/sae-pickle-sha256.json` once, then `environment/.venv/bin/python scripts/convert_saes.py results/dev/sae-pickle-sha256.json <shared cache>/models/saprmarks-pythia-70m-deduped-saes-st results/dev/sae-conversion.json` (about 2.56 GB of free cache needed).
- Code and data: github.com/saprmarks/feature-circuits at 7fbd82b.

Experiments run with no credentials in the environment.
