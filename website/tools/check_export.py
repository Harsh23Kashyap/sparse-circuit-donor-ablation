"""Check an exported pair file against the bundled data.json: provenance, claim ids and every value. Exit 1 on any mismatch."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CANDIDATES = [os.path.join(HERE, "..", "dist", "data.json"), os.path.join(HERE, "..", "public", "data.json")]


def main(path):
    data_path = next((p for p in CANDIDATES if os.path.exists(p)), None)
    if not data_path:
        print("FAIL no bundled data.json")
        return 1
    data = json.load(open(data_path))
    exp = json.load(open(path))
    problems = []
    for key in ("package_version", "data_sha256"):
        if exp.get(key) != data.get(key):
            problems.append(f"{key} does not match the bundled data")
    ids = {c["id"] for c in data["claims"]}
    if not exp.get("claim_ids") or not set(exp["claim_ids"]) <= ids:
        problems.append("claim_ids missing or unknown")
    pair = exp.get("pair", {})
    i = pair.get("i")
    if not isinstance(i, int) or not 0 <= i < len(data["cases"]):
        problems.append("pair index out of range")
    else:
        case = data["cases"][i]
        for k in ("case", "clean", "patch"):
            if pair.get(k) != case[k]:
                problems.append(f"pair {k} differs from the bundled data")
        size = exp.get("circuit_nodes")
        if size not in ("303", "1013"):
            problems.append("circuit_nodes is not 303 or 1013")
        elif exp.get("values") != case[size]:
            problems.append("values differ from the bundled data")
    for p in problems:
        print("FAIL", p)
    print("export check", "FAIL" if problems else "PASS")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
