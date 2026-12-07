"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from project_data import build  # noqa: E402

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")


def main():
    data = json.load(open(DIST))
    claims = {c["id"]: c for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    problems = []
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
        elif src["text"] != c["text"] or src["display_values"] != c["display_values"]:
            problems.append(f"claim {c['id']} differs from claims.json")
    fresh = build()
    for key in ("cases", "source", "data_sha256", "package_version"):
        if fresh[key] != data.get(key):
            problems.append(f"field {key} differs from a fresh projection of results/")
    for c in data["cases"]:
        for k in ("303", "1013"):
            v = c[k]
            if abs((v["donor_same"] - v["donor_opposite"]) - v["d"]) > 0.0015:
                problems.append(f"case {c['i']} at {k}: same minus opposite does not equal d")
    for p in problems:
        print("FAIL", p)
    print("projection check", "FAIL" if problems else "PASS", f"({len(data['cases'])} cases)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
