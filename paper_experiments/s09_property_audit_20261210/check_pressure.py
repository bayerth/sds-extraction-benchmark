"""Offline diagnostic for the two WD-40 pressure rows in the archived answers."""
import json
import re
from collections import Counter
from pathlib import Path


def pressure_rows(node):
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "Vapor_Pressure":
                yield from value
            else:
                yield from pressure_rows(value)
    elif isinstance(node, list):
        for child in node:
            yield from pressure_rows(child)


def read_pair(record):
    text = " ".join(v for v in record.values() if isinstance(v, str)).replace(",", ".")
    pressure, = re.findall(r"(\d+(?:\.\d+)?)\s*bar\b", text)
    temperature, = re.findall(r"(\d+)\s*°C\b", text)
    return pressure, temperature


def matched_rows(actual, expected):
    return sum((Counter(actual) & Counter(expected)).values())


if __name__ == "__main__":
    folder = Path(__file__).resolve().parent
    evidence = json.loads((folder / "evidence.json").read_text())
    reference = evidence["references"]["WD40_MultiUse_EN_WD40"]
    gt = json.loads((folder.parents[1] / reference["gt"]).read_text())
    expected = list(map(read_pair, pressure_rows(gt)))
    assert expected == [("9.4", "50"), ("7.2", "20")]
    cases = 0
    for response in evidence["responses"]:
        if "WD40" not in response["doc_id"]:
            continue
        pairs = list(map(read_pair, pressure_rows(response["section"])))
        # Count all copies before collapsing the explicitly reviewed duplicate groups.
        assert Counter(pairs) in (Counter(expected), Counter(expected * 2))
        distinct = list(dict.fromkeys(pairs))
        assert matched_rows(distinct, expected) == 2
        assert matched_rows(list(reversed(distinct)), expected) == 2
        swapped = [(distinct[0][0], distinct[1][1]), (distinct[1][0], distinct[0][1])]
        assert matched_rows(swapped, expected) == 0
        assert matched_rows(distinct[:1], expected) == 1
        cases += 1
    assert cases == 8
    print(f"{cases} responses passed: original 2/2, reordered 2/2, swapped 0/2, one omitted 1/2.")
