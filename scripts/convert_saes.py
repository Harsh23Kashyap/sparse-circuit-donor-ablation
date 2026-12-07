"""One-time conversion of the released ae.pt pickles to safetensors, under the package standard's pickle rule.

Each member is read into memory from the zip over HTTP (no pickle file touches disk), its sha256 is checked
against results/dev/sae-pickle-sha256.json, it is loaded only with torch.load(weights_only=True, map_location="cpu"),
written as <submodule>.safetensors, read back, and compared tensor by tensor (torch.equal, dtype, shape).
Any failure stops the run before the next member. Writes a JSON record that must not already exist.
"""
import hashlib
import io
import json
import os
import re
import sys
import zipfile

import torch
from safetensors.torch import load_file, save_file

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hash_sae_pickles import URL, RangeFile  # noqa: E402

KEYS = {"encoder.weight", "encoder.bias", "decoder.weight", "bias"}


def submodule(member):
    if "/embed/" in member:
        return "embed"
    m = re.search(r"/(attn|mlp|resid)_out_layer(\d)/", member)
    if not m:
        raise SystemExit(f"unrecognised member {member}")
    return f"{m.group(1)}_{m.group(2)}"


def main(hashes_path, out_dir, record_path):
    with open(hashes_path) as f:
        expected = {r["member"]: r["sha256"] for r in json.load(f)["pickles"]}
    record = open(record_path, "x")
    os.makedirs(out_dir, exist_ok=True)
    zf = zipfile.ZipFile(RangeFile(URL))
    rows = []
    for info in zf.infolist():
        if not info.filename.endswith("ae.pt"):
            continue
        raw = zf.read(info)
        got = hashlib.sha256(raw).hexdigest()
        if got != expected.get(info.filename):
            raise SystemExit(f"sha256 mismatch for {info.filename}: {got}")
        state = torch.load(io.BytesIO(raw), weights_only=True, map_location="cpu")
        del raw
        if set(state) != KEYS:
            raise SystemExit(f"unexpected keys in {info.filename}: {sorted(state)}")
        name = submodule(info.filename)
        path = os.path.join(out_dir, f"{name}.safetensors")
        if os.path.exists(path):
            raise SystemExit(f"refusing to overwrite {path}")
        save_file({k: v.contiguous() for k, v in state.items()}, path)
        back = load_file(path)
        for k, v in state.items():
            w = back[k]
            if not (w.dtype == v.dtype and w.shape == v.shape and torch.equal(w, v)):
                raise SystemExit(f"tensor mismatch {name}.{k}")
        with open(path, "rb") as f:
            st_sha = hashlib.sha256(f.read()).hexdigest()
        rows.append({"member": info.filename, "pickle_sha256": got, "submodule": name,
                     "safetensors": os.path.basename(path), "safetensors_sha256": st_sha,
                     "tensors": {k: [str(v.dtype), list(v.shape)] for k, v in state.items()}, "equal": True})
        print(name, st_sha, flush=True)
    with record:
        json.dump({"source": URL, "converted": rows, "all_equal": len(rows) == len(expected)}, record, indent=1)


if __name__ == "__main__":
    main(*sys.argv[1:4])
