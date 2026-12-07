import os
import sys

import pytest
import torch as t

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import donor_ablation as da  # noqa: E402


def tiny_sae(d=4, k=8, seed=0):
    g = t.Generator().manual_seed(seed)
    return da.SAE({
        "encoder.weight": t.randn(k, d, generator=g),
        "encoder.bias": t.randn(k, generator=g),
        "decoder.weight": t.randn(d, k, generator=g),
        "bias": t.randn(d, generator=g),
    })


def test_splice_keeps_input_when_everything_is_kept():
    sae = tiny_sae()
    x = t.randn(3, 2, 4)
    f = sae.encode(x)
    y = da.splice(x, sae, t.ones_like(f, dtype=t.bool), t.ones(3, 2, 1, dtype=t.bool), t.zeros_like(f), t.zeros_like(x))
    assert t.allclose(y, x, atol=1e-5)


def test_splice_returns_ablation_value_when_nothing_is_kept():
    sae = tiny_sae()
    x = t.randn(3, 2, 4)
    abl_f = t.rand(3, 2, 8)
    abl_err = t.randn(3, 2, 4)
    y = da.splice(x, sae, t.zeros(3, 2, 8, dtype=t.bool), t.zeros(3, 2, 1, dtype=t.bool), abl_f, abl_err)
    assert t.allclose(y, sae.decode(abl_f) + abl_err, atol=1e-5)


def test_donors_match_and_oppose_number():
    cases = ["plural", "singular", "plural", "singular", "plural", "singular"]
    same, opp = da.assign_donors(cases, seed=3)
    flip = {"plural": "singular", "singular": "plural"}
    for i, c in enumerate(cases):
        assert same[i] != i and opp[i] != i
        assert flip[cases[same[i]]] == c
        assert flip[cases[opp[i]]] != c


def test_donors_are_deterministic():
    cases = ["plural", "singular"] * 5
    assert da.assign_donors(cases, 1) == da.assign_donors(cases, 1)


def test_open_new_refuses_overwrite(tmp_path):
    p = tmp_path / "r.jsonl"
    with da.integrity.open_new(str(p)) as f:
        f.write("x")
    with pytest.raises(FileExistsError):
        da.integrity.open_new(str(p))


def test_submodule_count_matches_released_saes():
    assert len(da.SUBMODULES) == 19
