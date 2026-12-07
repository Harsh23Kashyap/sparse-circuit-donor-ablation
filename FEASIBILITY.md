# Feasibility

Checked 2026-12-02.

## Tools and install (actual local execution)
- uv 0.11.31 (Homebrew), CPython 3.11.15.
- Commands run: `uv lock --python 3.11` (89 packages resolved) and `uv sync --frozen --python 3.11` in environment/, both with UV_CACHE_DIR set to the shared cache. Exit 0.
- Import check: torch 2.4.1, nnsight 0.3.7, transformers 4.46.3, safetensors imported. environment/.venv is 834 MB.
- Lockfile: environment/uv.lock, sha256 2850607aa625c924211e682016d686111219198f4eb0249bfa1fe7bda6485d1d.
- Tests: `environment/.venv/bin/python -m pytest -q tests`, 6 of 6 passed.

## Pinned inputs
- Code: github.com/saprmarks/feature-circuits at 7fbd82b895ae16294f4e6fc7bfc675d1d680d659 (shared cache clone).
- Data: simple_train.json sha256 38eb04f0f3392a6e2fc1bdda025fb402ccea44c582f963b558deeb21d77a2cad, simple_test.json sha256 59d71a81d02627e3045ab1806f16398dda1055d744d08d816717bec7580eec44.
- Model: EleutherAI/pythia-70m-deduped revision e93a9faa9c77e5d09219f6c868bfc7a1bd65593c. Downloaded 2026-12-02 (actual local execution) to cache/models/EleutherAI/pythia-70m-deduped@e93a9faa9c77e5d09219f6c868bfc7a1bd65593c: model.safetensors 166,029,852 bytes, sha256 3da388330e4549156d76b58d6d268c63cd005e9336b4f4d2d378421e7b7a33fd (equal to the Hub LFS oid); config.json sha256 002050231a9b1ec3ac77aa6b9b3bbdc4d923f4068a7dd33b8da72a9bd6ad9a43; tokenizer.json sha256 c24618a1b3e6a38167beff1c72cffd126c3a66254347304b50547d12c5f25624. pytorch_model.bin was not fetched.
- SAEs: saprmarks/pythia-70m-deduped-saes, dictionaries_pythia-70m-deduped_10.zip. Not downloaded. Member listing read over HTTP range requests: 19 ae.pt files of 134,352,680 bytes each, 2,552,707,038 bytes unpacked.

## Preflight results
- Disk: 20 GiB free on the system volume.
- Shared cache: 14.79 GiB used of the 15 GB cap, so neither the SAEs nor the model fit without an eviction, which only the orchestrator may do. A per-package copy would also break the 3 GB package limit (2.55 GB SAEs plus 0.83 GB environment).
- File format: the released SAEs are torch pickle files. The isolation rule allows only safetensors or GGUF. A third-party safetensors conversion exists (huggingface.co/ctigges/pythia-70m-deduped__res-sm_processed, __mlp-sm_processed, __att-sm_processed; 134,351,168 bytes per file), but it states no license and its equality to the released weights is unchecked.
- Compute: not measured. SELECTION.md's estimate (under 15 minutes per structure on CPU) remains an estimate.

## Verdict
Environment ready. Baseline and extension blocked on the SAE inputs: one of (a) a cache eviction of about 2.7 GB plus approval to load ae.pt with torch.load(weights_only=True) once to write safetensors, or (b) approval to use the ctigges conversion after a tensor-equality check on one submodule.

## Relaunch, 2026-12-02: SAE conversion route
- Approved route: one-time conversion of each ae.pt with torch.load(path, weights_only=True, map_location="cpu"); stop and park if it raises.
- Source: https://huggingface.co/saprmarks/pythia-70m-deduped-saes/resolve/50a434461d36ed78d1b0b901944e6edc829f1dce/dictionaries_pythia-70m-deduped_10.zip, repo revision 50a434461d36ed78d1b0b901944e6edc829f1dce, zip 2,369,891,306 bytes, LFS sha256 e8e320f0d068b2edf6b43ae2b641c96aaf0b3e5631cf173576325d4ad75c7979.
- Licence: the Hub model card metadata says MIT (license: mit); the repo README is 24 bytes with no further terms. Use here is local only and the converted files are not redistributed.
- Per-pickle sha256: scripts/hash_sae_pickles.py reads each member over HTTP range requests and hashes it in memory, with no pickle written to disk and none unpickled. Output: results/dev/sae-pickle-sha256.json. Not run: the job waited about 13 minutes in the shared heavy-job queue without starting and was stopped at the time box, so no per-pickle sha256 is recorded yet. The conversion must not start until this file exists.
- Conversion: scripts/convert_saes.py checks each member against that hash, loads it with weights_only=True, writes <submodule>.safetensors to cache/models/saprmarks-pythia-70m-deduped-saes-st/, reads it back, checks torch.equal plus dtype and shape for all 4 tensors, and records the new sha256 in results/dev/sae-conversion.json. Pickles exist only in memory, so nothing is left to delete. Listed in codex-tasks.json as fetch-convert-verify-saes, offline_ok false. Not run.
- Why not run: cache size measured in Python from file sizes was 16,983,904,547 bytes before this stage; the model added 168,145,000 bytes (about 17.15 GB now). The 19 safetensors files need about 2,552,700,000 bytes, so the cache would reach about 19.7 GB, over the 18 GB cap. The 12 submodules at layers 2 to 5 alone (about 1.61 GB) would reach about 18.8 GB, also over. The orchestrator note says not to evict, so the conversion waits for cache space.

## Conversion run, 2026-12-02 (actual local execution)
- scripts/hash_sae_pickles.py ran under prt heavy: results/dev/sae-pickle-sha256.json, 19 of 19 ae.pt members hashed in memory (134,352,680 bytes each), source https://huggingface.co/saprmarks/pythia-70m-deduped-saes/resolve/50a434461d36ed78d1b0b901944e6edc829f1dce/dictionaries_pythia-70m-deduped_10.zip, revision 50a434461d36ed78d1b0b901944e6edc829f1dce.
- scripts/convert_saes.py ran under prt heavy: each member checked against its sha256, loaded with torch.load(weights_only=True, map_location="cpu") with no exception, written to cache/models/saprmarks-pythia-70m-deduped-saes-st/, read back, torch.equal plus dtype and shape equal for 4 of 4 tensors in 19 of 19 files (results/dev/sae-conversion.json, all_equal true). Tensors are float32; each file is 134,351,176 bytes, 2,552,672,344 bytes in total.
- Rehash of the 19 safetensors files on disk against the recorded sha256: 0 mismatches of 19 (results/dev/sae-rehash.txt).
- Pickles were held only in memory, so no pickle file was written and none needed deleting.

| ae.pt member | pickle sha256 | safetensors sha256 |
|---|---|---|
| attn_out_layer0/10_32768/ae.pt | ba6cf42d1764a1b279ed7f35b782e88574cd666fe3f92c5f435e151151e03300 | e9db151fec43c0b672b08209d237ec7d0b11cb0f4315dab7871cb37456d6e20b |
| mlp_out_layer0/10_32768/ae.pt | 17b55aebfb89cb5e9a0c9ab208515d1aad5bdfddfc09c76b31d8033d39d687d6 | 1d268b3d47346a2d8f5cf7688bfa93c6676da4bd17d183093fd2ee25782a2e15 |
| resid_out_layer0/10_32768/ae.pt | c5778b108ca612e73fd9979bd0818303059277817cd14ed9c7eab17316865d4a | 67b141bc1b6e229fe765d46d1798297e67490ef9e2d8f0f46265c3b052bd481d |
| attn_out_layer1/10_32768/ae.pt | 8acd6efffe36c13fab8c0022b20af03b2d9a2c717c0b2058cd01dccd128f5711 | 05d2d73babfd6444bf8b4c1877903be4c8c1268c451a116908c438dccc86349b |
| mlp_out_layer1/10_32768/ae.pt | c599936e5f48cf3b93659c1109924d9999c25adc9367e022b7488f0d90da07ce | 4d74f071da6f2217aaf7d04c3223815639d7473fccc41901e7a8eb754fd95133 |
| resid_out_layer1/10_32768/ae.pt | 11220afb2caca4ec8be0a9047031f3cd07a5d3d10b88154f6926d3a655d615f1 | f0d493520bdfb02e7bd325f34bd3d13443d34fb90cced8bcd8f885f7e11d6e85 |
| attn_out_layer2/10_32768/ae.pt | 6a77698ab6ddb3509ab08b3468599b0e6d7b5465bc611954755023f8ce9c6940 | c4f8dbf93631851d6dd9ba6456caa8c58a74a947ecb02360e1193e3bdc8c618f |
| mlp_out_layer2/10_32768/ae.pt | 1bce79240c512e407f70072ff77e6e0aed29045f6b2a55c5254aa2df78199114 | 2797b61b168d11ec2fb18cf6b878286b6fbaf486ea61884b5f7d293ad9000b51 |
| resid_out_layer2/10_32768/ae.pt | 5cc20e87a3f16f7fce3443f8bce29cd6b9b4679422fdb0cc9691f966a6ca3525 | 5324473eb0353cddc16f7e61f9ad08de03d10fd4e71a435d7cc7c8805b8397f9 |
| attn_out_layer3/10_32768/ae.pt | 595e81c0d50d5bea5e07f06e33f9fbe61260e75dd4bfa522eed39780bcdaa082 | a57b033b23aa62f58e70dd96bf19d17f616ddf8dc29d50ed2238c53aef7ad105 |
| mlp_out_layer3/10_32768/ae.pt | a912120259d0f5961e248db32294e01f2ddb7cb1396ce3ef28fc2b16ea84dd6f | 9af7ec8a45143535d81e75c98a4214f1ea33da9173b11a8a3aa5d8fe90a88b6d |
| resid_out_layer3/10_32768/ae.pt | e68260af587f9dc177b171747022c4c032ba44946fe51333e46558ed9690d2a7 | 7bb08be48059595bd57cc74af1977d0b3bcc4c31e60e99760bc4039eec655756 |
| attn_out_layer4/10_32768/ae.pt | 383d130eeab522b47042444ddf22f9628be2138c92e1a6a0cdfb02f20105e5cc | 516b7862e4f8d033ef23474d9cc1327aaec2ef721a4f26bb48358312245a5255 |
| mlp_out_layer4/10_32768/ae.pt | 19a7e817cc801a980078b0598e39cc86a3ab057ca3b4e2059608465ca95230de | 9fbf136515ca306ded7b931895970088c6e6b32a456d2c560e9a56c54ce53fd7 |
| resid_out_layer4/10_32768/ae.pt | 0c78a5ec305f1654406372fcc6172c6f033001e031270eb8d3c75e6aec09c9dd | c2043d0b97158f9b5034f3feda7fe6446ccadf31e93cc67709f332f7d522658f |
| attn_out_layer5/10_32768/ae.pt | 2507a802ef9e166c05d77323eabd4147880f8d81f0d35ed9a142c751ae09d2ed | d690f25590904ebf8cb50155228df27fe4b1b69c7636545e45f756ec60dba0e3 |
| mlp_out_layer5/10_32768/ae.pt | 2d702085c01dc40c583b05cc46bd2964af6b36c054020f65b1afb1f2780dc773 | 9a07df68ef9068a6c48cb09510fdfd411d726cbfcc80f1996f148d78c011c266 |
| resid_out_layer5/10_32768/ae.pt | ffb563fd95485a1cbb31a0b152827c1da9944bb0618ecab20cf91373f509ea9f | 7d8b890471890f94d97fa7bf966745fc9dd9825b279f5ecb506897b534b8aaf9 |
| embed/10_32768/ae.pt | ad00467ab48f3a1da2c350583688bc06759ebbb9ad77cd3e4dc210c2b5df835f | 405078dcfe8d8a589d10c0e3eabc90d131e48974898046fd687dec87ef8a24d8 |

## Verdict after conversion
Environment, model and SAEs ready. The conversion-route blocker above is closed.
