"""Node-only circuit discovery for the simple agreement set, a plain-torch port of upstream circuit.py --nodes_only
--aggregation none (attribution._pe_ig, steps 10). Upstream loads ae.pt pickles and saves a .pt pickle, so it is not
run directly here; this script reads the converted safetensors SAEs and writes safetensors.

For each submodule on its own, its SAE features and error are interpolated from clean to patch in 10 steps while the
model runs on the clean prompt; effect = mean gradient of m = logit(patch answer) - logit(clean answer) times
(patch - clean). Features keep [pos, d]; errors are contracted to [pos, 1]. Effects are averaged over pairs.

Also writes the development slice (simple_train rows 101 to 200) after the upstream filter, as JSONL.
"""
import argparse
import json
import os
import sys

import torch as t
from safetensors.torch import load_file, save_file

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
from donor_ablation import SAE, SUBMODULES, module_for  # noqa: E402


def keep_rows(rows, tok):
    """Upstream data_loading_utils.load_examples filter: one-token answers, equal prefix lengths, no merge
    across the prefix/answer boundary, then only rows of the minimum prefix length."""
    ok = []
    for r in rows:
        cp, pp = tok(r["clean_prefix"]).input_ids, tok(r["patch_prefix"]).input_ids
        ca, pa = tok(r["clean_answer"]).input_ids, tok(r["patch_answer"]).input_ids
        if len(ca) != 1 or len(pa) != 1 or len(cp) != len(pp):
            continue
        if cp + ca != tok(r["clean_prefix"] + r["clean_answer"]).input_ids:
            continue
        if pp + pa != tok(r["patch_prefix"] + r["patch_answer"]).input_ids:
            continue
        ok.append((len(cp), r))
    if not ok:
        return []
    m = min(n for n, _ in ok)
    return [r for n, r in ok if n == m]


def states(model, saes, ids):
    out = {}
    hooks = []
    for name in SUBMODULES:
        def hook(_m, _i, o, name=name):
            x = o[0] if isinstance(o, tuple) else o
            f = saes[name].encode(x)
            out[name] = (f.detach(), (x - saes[name].decode(f)).detach())
        hooks.append(module_for(model, name).register_forward_hook(hook))
    with t.no_grad():
        model(ids)
    for h in hooks:
        h.remove()
    return out


def ig_effect(model, sae, name, clean, cs, ps, ca, pa, steps=10):
    fc, rc = cs
    fp, rp = ps
    alphas = t.arange(steps, dtype=fc.dtype).view(steps, 1, 1, 1) / steps
    f = ((1 - alphas) * fc + alphas * fp).reshape(-1, *fc.shape[1:]).requires_grad_()
    r = ((1 - alphas) * rc + alphas * rp).reshape(-1, *rc.shape[1:]).requires_grad_()
    ids = clean.repeat(steps, 1)

    def hook(_m, _i, o):
        y = sae.decode(f) + r
        return (y,) + tuple(o[1:]) if isinstance(o, tuple) else y

    h = module_for(model, name).register_forward_hook(hook)
    logits = model(ids).logits[:, -1, :]
    h.remove()
    m = logits.gather(1, pa.repeat(steps)[:, None]) - logits.gather(1, ca.repeat(steps)[:, None])
    m.sum().backward()
    gf = f.grad.view(steps, *fc.shape).mean(0)
    gr = r.grad.view(steps, *rc.shape).mean(0)
    act = gf * (fp - fc)
    resc = (gr * (rp - rc)).sum(-1, keepdim=True)
    return act.mean(0), resc.mean(0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model_dir", required=True)
    ap.add_argument("--sae_dir", required=True)
    ap.add_argument("--train", required=True)
    ap.add_argument("--out_nodes", required=True)
    ap.add_argument("--out_dev", required=True)
    ap.add_argument("--batch", type=int, default=10)
    a = ap.parse_args()
    for p in (a.out_nodes, a.out_dev):
        if os.path.exists(p):
            sys.exit(f"refusing to overwrite {p}")

    from transformers import AutoTokenizer, GPTNeoXForCausalLM
    t.manual_seed(0)
    tok = AutoTokenizer.from_pretrained(a.model_dir)
    model = GPTNeoXForCausalLM.from_pretrained(a.model_dir, use_safetensors=True).eval()
    for p in model.parameters():
        p.requires_grad_(False)
    saes = {n: SAE(load_file(os.path.join(a.sae_dir, f"{n}.safetensors"))) for n in SUBMODULES}

    with open(a.train) as f:
        rows = [json.loads(line) for line in f]
    disc = keep_rows(rows[0:100], tok)
    dev = keep_rows(rows[100:200], tok)
    with open(a.out_dev, "x") as f:
        for r in dev:
            f.write(json.dumps(r) + "\n")

    totals = {}
    for b in range(0, len(disc), a.batch):
        batch = disc[b:b + a.batch]
        clean = t.tensor([tok(r["clean_prefix"]).input_ids for r in batch])
        patch = t.tensor([tok(r["patch_prefix"]).input_ids for r in batch])
        ca = t.tensor([tok(r["clean_answer"]).input_ids[-1] for r in batch])
        pa = t.tensor([tok(r["patch_answer"]).input_ids[-1] for r in batch])
        cs, ps = states(model, saes, clean), states(model, saes, patch)
        for name in SUBMODULES:
            act, resc = ig_effect(model, saes[name], name, clean, cs[name], ps[name], ca, pa)
            w = len(batch)
            prev = totals.get(name, (0, 0))
            totals[name] = (prev[0] + w * act, prev[1] + w * resc)
        print(f"batch {b // a.batch + 1} of {(len(disc) + a.batch - 1) // a.batch}", flush=True)
    n = len(disc)
    out = {}
    for name, (act, resc) in totals.items():
        out[f"{name}.act"] = (act / n).contiguous()
        out[f"{name}.resc"] = (resc / n).contiguous()
    save_file(out, a.out_nodes, metadata={"discovery_pairs": str(n), "dev_pairs": str(len(dev)),
                                          "source": "simple_train rows 1-100 (discovery), 101-200 (dev)"})
    print(json.dumps({"discovery_pairs": n, "dev_pairs": len(dev)}))


if __name__ == "__main__":
    main()
