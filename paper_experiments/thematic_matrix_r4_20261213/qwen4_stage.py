"""Rebuild all R4 messages offline and compare them to the frozen Carbon evidence."""
import csv
import json
import os
from collections import Counter
from unittest.mock import patch

import carbon_run as carbon
from stage_hosted import m, images, image_parts, rows

STAGE = m.OUT / "qwen4-inputs"


def prepare():
    rows()  # Check the frozen file manifest before rebuilding.
    cases = m.HERE / "carbon-results/cases.csv"
    assert carbon.digest(cases.read_bytes()) == "b001512ca101f7b56f6187b2018a0c1813378e03b747b78f3955469ee70f5730"
    with cases.open() as stream:
        matrix = list(csv.DictReader(stream))
    assert len(matrix) == 660
    cfg = m.load("carbon-text-ss")
    plan = images.plan()
    assert sum(map(len, plan["page_images"].values())) == 148
    messages, items, hashes = {}, {}, {}
    counts = Counter()
    for mode in ("Text", "Images"):
        for strategy in ("ZS", "SS", "CoT"):
            arm = f"{mode}-{strategy}".lower()
            template = m.load("carbon-" + arm)
            template["sections"] = cfg["sections"]
            ex = m.extractor(template)
            for doc in cfg["documents"]:
                pdf = m.ROOT / cfg["sds_dir"] / (doc + ".pdf")
                hashes[doc] = m.runtime.sha(pdf)
                uid = mode + "." + doc
                for theme in cfg["sections"]:
                    row, = (r for r in matrix if (r["mode"], r["strategy"], r["doc"], r["theme"])
                            == (mode, strategy, doc, theme))
                    prepared = ex.prepare_section_request(pdf, theme)
                    assert not prepared["task"]
                    system, user = images.batch.body(prepared)["messages"]
                    assert m.dynamic.prompt_hash(system["content"]) == row["prompt"]
                    pid = strategy + "." + theme
                    assert messages.setdefault(pid, system) == system
                    if mode == "Images":
                        if uid not in messages:
                            messages[uid] = dict(role="user", content=[
                                dict(type="text", text=user["content"]), *image_parts(plan["page_images"][doc])])
                        assert messages[uid]["content"][0]["text"] == user["content"]
                    else:
                        assert messages.setdefault(uid, user) == user
                    cid = ".".join(("qwen4-" + arm, doc, theme))
                    items[cid] = [pid, uid]
                    counts[arm] += 1
    assert len(items) == 660 and len(messages) == 53 and set(counts.values()) == {110}
    checked = 0
    for cid, body in carbon.staged(*carbon.inventory()):
        refs = items[cid.replace("carbon-", "qwen4-", 1)]
        assert body["messages"] == [messages[k] for k in refs], cid
        checked += 1
    assert checked == 380
    STAGE.mkdir(mode=0o700)
    files = {}
    for key, message in messages.items():
        path = STAGE / (key + ".json")
        carbon.atomic(path, message)
        files[key] = m.runtime.sha(path)
    index = STAGE / "index.json"
    carbon.atomic(index, dict(items=items, files=files, pdf_sha256=hashes, checked=checked))
    print(counts, len(items), checked, m.runtime.sha(index))


if __name__ == "__main__":
    os.chdir(m.ROOT)
    if not __debug__:
        raise RuntimeError("Enable assertions")
    with patch("socket.socket.connect", side_effect=RuntimeError("Offline only")), \
            patch.object(m.workflow, "build_prompt", m.prompt):
        prepare()
