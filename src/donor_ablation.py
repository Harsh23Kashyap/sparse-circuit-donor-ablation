"""Faithfulness of a fixed sparse feature circuit under mean ablation and under number-matched donor ablation.

Off-circuit SAE features and error terms are replaced by (a) the per-position mean over the patch batch, as in the
paper's ablation.py, (b) a donor's patch-run values where the donor's patch subject has the same grammatical number
as the clean subject, or (c) a donor whose patch subject has the opposite number. One forward pass per arm.
"""
import argparse
import json
import os
import sys

import torch as t
from safetensors.torch import load_file

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLKIT = os.path.join(os.path.dirname(os.path.dirname(PKG)), "toolkit")
sys.path.insert(0, TOOLKIT)
from prt import integrity  # noqa: E402

SUBMODULES = ["embed"] + [f"{kind}_{l}" for l in range(6) for kind in ("attn", "mlp", "resid")]
ARMS = ("full", "empty_mean", "mean", "donor_same", "donor_opposite")


class SAE:
    """dictionary_learning AutoEncoder forward pass: f = relu(W_e (x - b) + b_e), x_hat = W_d f + b."""

    def __init__(self, tensors):
        self.W_e = tensors["encoder.weight"]
        self.b_e = tensors["encoder.bias"]
        self.W_d = tensors["decoder.weight"]
        self.b = tensors["bias"]

    def encode(self, x):
        return t.relu((x - self.b) @ self.W_e.T + self.b_e)

    def decode(self, f):
        return f @ self.W_d.T + self.b


def layer_of(name):
    return -1 if name == "embed" else int(name.split("_")[1])


def assign_donors(cases, seed):
    """For each pair i, pick one donor j != i whose patch number equals case[i] (same) and one where it differs."""
    g = t.Generator().manual_seed(seed)
    n = len(cases)
    patch_number = ["singular" if c == "plural" else "plural" for c in cases]
    same, opposite = [], []
    for i in range(n):
        pool_same = [j for j in range(n) if j != i and patch_number[j] == cases[i]]
        pool_opp = [j for j in range(n) if j != i and patch_number[j] != cases[i]]
        same.append(pool_same[int(t.randint(len(pool_same), (1,), generator=g))])
        opposite.append(pool_opp[int(t.randint(len(pool_opp), (1,), generator=g))])
    return same, opposite


def splice(x, sae, keep_f, keep_err, abl_f, abl_err):
    """Keep circuit features and kept errors from x; take everything else from the ablation values."""
    f = sae.encode(x)
    err = x - sae.decode(f)
    f_new = t.where(keep_f, f, abl_f)
    err_new = t.where(keep_err, err, abl_err)
    return sae.decode(f_new) + err_new


def module_for(model, name):
    if name == "embed":
        return model.gpt_neox.embed_in
    kind, l = name.split("_")
    layer = model.gpt_neox.layers[int(l)]
    return {"attn": layer.attention, "mlp": layer.mlp, "resid": layer}[kind]


def capture(model, saes, ids):
    states = {}
    hooks = []
    for name in SUBMODULES:
        def hook(_m, _inp, out, name=name):
            x = out[0] if isinstance(out, tuple) else out
            f = saes[name].encode(x)
            states[name] = (f, x - saes[name].decode(f))
        hooks.append(module_for(model, name).register_forward_hook(hook))
    with t.no_grad():
        model(ids)
    for h in hooks:
        h.remove()
    return states


def run_arm(model, saes, ids, masks, abl, active):
    hooks = []
    for name in active:
        def hook(_m, _inp, out, name=name):
            x = out[0] if isinstance(out, tuple) else out
            keep_f, keep_err = masks[name]
            abl_f, abl_err = abl[name]
            y = splice(x, saes[name], keep_f, keep_err, abl_f, abl_err)
            return (y,) + tuple(out[1:]) if isinstance(out, tuple) else y
        hooks.append(module_for(model, name).register_forward_hook(hook))
    with t.no_grad():
        logits = model(ids).logits[:, -1, :]
    for h in hooks:
        h.remove()
    return logits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model_dir", required=True)
    ap.add_argument("--sae_dir", required=True, help="one <submodule>.safetensors per submodule")
    ap.add_argument("--nodes", required=True, help="safetensors of node effects: <submodule>.act [pos, d], <submodule>.resc [pos, 1]")
    ap.add_argument("--data", required=True)
    ap.add_argument("--threshold", type=float, required=True)
    ap.add_argument("--start_layer", type=int, default=2)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", required=True, help="new JSONL file inside results/")
    a = ap.parse_args()

    if not os.path.exists(os.path.join(PKG, "results/freeze.json")):
        sys.exit("no seal: results/freeze.json is missing")
    changed = integrity.check_seal(PKG)
    if changed:
        sys.exit("seal broken: " + "; ".join(changed))
    out = integrity.open_new(a.out)

    from transformers import AutoTokenizer, GPTNeoXForCausalLM
    tok = AutoTokenizer.from_pretrained(a.model_dir)
    model = GPTNeoXForCausalLM.from_pretrained(a.model_dir, use_safetensors=True).eval()
    saes = {n: SAE(load_file(os.path.join(a.sae_dir, f"{n}.safetensors"))) for n in SUBMODULES}
    effects = load_file(a.nodes)

    with open(a.data) as f:
        rows = [json.loads(line) for line in f]
    clean = t.tensor([tok(r["clean_prefix"]).input_ids for r in rows])
    patch = t.tensor([tok(r["patch_prefix"]).input_ids for r in rows])
    clean_ans = t.tensor([tok(r["clean_answer"]).input_ids[-1] for r in rows])
    patch_ans = t.tensor([tok(r["patch_answer"]).input_ids[-1] for r in rows])
    cases = [r["case"] for r in rows]
    n = len(rows)

    active = [s for s in SUBMODULES if layer_of(s) >= a.start_layer]
    masks = {s: (effects[f"{s}.act"].abs() > a.threshold, effects[f"{s}.resc"].abs() > a.threshold) for s in active}
    empty = {s: (t.zeros_like(m[0]), t.zeros_like(m[1])) for s, m in masks.items()}
    n_nodes = int(sum(int(m[0].sum()) + int(m[1].sum()) for m in masks.values()))

    pstates = capture(model, saes, patch)
    mean_abl = {s: (pstates[s][0].mean(0, keepdim=True).expand_as(pstates[s][0]),
                    pstates[s][1].mean(0, keepdim=True).expand_as(pstates[s][1])) for s in active}
    same, opp = assign_donors(cases, a.seed)
    donor = {k: {s: (pstates[s][0][idx], pstates[s][1][idx]) for s in active}
             for k, idx in (("donor_same", same), ("donor_opposite", opp))}

    def metric(logits):
        return (logits.gather(1, clean_ans[:, None]) - logits.gather(1, patch_ans[:, None])).squeeze(1)

    with t.no_grad():
        m = {"full": metric(model(clean).logits[:, -1, :])}
    m["empty_mean"] = metric(run_arm(model, saes, clean, empty, mean_abl, active))
    m["mean"] = metric(run_arm(model, saes, clean, masks, mean_abl, active))
    for k in ("donor_same", "donor_opposite"):
        m[k] = metric(run_arm(model, saes, clean, masks, donor[k], active))

    with out:
        for i in range(n):
            rec = {"i": i, "case": cases[i], "donor_same": same[i], "donor_opposite": opp[i], "n_nodes": n_nodes,
                   "threshold": a.threshold, "start_layer": a.start_layer, "seed": a.seed}
            rec.update({k: float(m[k][i]) for k in ARMS})
            out.write(json.dumps(rec) + "\n")


if __name__ == "__main__":
    main()
