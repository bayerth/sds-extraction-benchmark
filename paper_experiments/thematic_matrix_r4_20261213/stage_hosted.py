"""Create and audit hosted input files offline. This module has no submit action."""
import argparse
import csv
from collections import Counter
import json
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import matrix as m
from paper_experiments.thematic_dynamic_single_shot_sol_images_20261212 import run_images as images
from src.connectors.pdf_connector import OpenAIPDFClient, b64

STAGE=m.OUT/"offline"
INDEX=STAGE/"index.json"
LIMIT=145_000_000


def rows():
    assert m.runtime.sha(m.MANIFEST)==m.MANIFEST.with_suffix(".sha256").read_text().strip()
    for path,digest in json.loads(m.MANIFEST.read_bytes())["files"].items():
        assert m.runtime.sha(path)==digest,path
    return [r for r in csv.DictReader((m.HERE/"requests.csv").open()) if r["local"]=="False"]


def key(r):
    return r["arm"]+"."+r["doc"]+"."+r["theme"]


def image_parts(pages):
    return [dict(type="image_url",image_url=dict(detail="high",
                url="data:image/jpeg;base64,"+b64((m.ROOT/path).read_bytes()))) for path in pages]


def stage():
    if STAGE.exists():
        raise FileExistsError("Use verify for an existing offline directory")
    plan=images.plan()
    assert sum(map(len,plan["page_images"].values()))==148
    jobs=rows()
    STAGE.mkdir(mode=0o700)
    parts={}
    cached_doc=None
    for name in sorted({r["arm"] for r in jobs}):
        cfg=m.load(name)
        assert not cfg["run_enabled"] and cfg["dry_run"]
        ex=m.extractor(cfg)
        model,=cfg["models"]
        carbon=model["provider"]=="openrouter"
        if carbon:
            client=OpenAIPDFClient(SimpleNamespace(timeout=1800,max_retries=0), model["model"],
                                    reasoning="low",**model["client_kwargs"])
        part=None
        for r in (r for r in jobs if r["arm"]==name):
            pdf=Path(cfg["sds_dir"])/(r["doc"]+".pdf")
            assert m.runtime.sha(pdf)==r["pdf_sha256"]
            prepared=ex.prepare_section_request(pdf,r["theme"])
            assert m.dynamic.prompt_hash(prepared["system_message"])==r["prompt_sha1"]
            assert prepared["input_chars"]==int(r["input_chars"]) and not prepared["task"]
            body=images.batch.body(prepared)
            if r["mode"]=="Images":
                if r["doc"]!=cached_doc:
                    cached_doc=r["doc"]
                    pages=image_parts(plan["page_images"][cached_doc])
                user=body["messages"][1]
                user["content"]=[dict(type="text",text=user["content"]),*pages]
                images.input_bound(body)
            else:
                images.batch.upper_cost(body)
            if carbon:
                body=client._build_chat_request_kwargs(body["messages"],model["model"],
                            cfg["temperature"],max_output_tokens=model["max_output_tokens"])
                body.update(body.pop("extra_body"))
            assert body["model"]==model["model"]
            item=dict(custom_id=key(r),body=body)
            if not carbon:
                item.update(method="POST",url=images.batch.URL)
            line=images.serialize(item)
            assert len(line)<LIMIT
            if part is None or part.stat().st_size+len(line)>LIMIT:
                part=STAGE/f"{name}-{len(parts)+1:02d}.jsonl"
                parts[part.name]=dict(arm=name,count=0)
            with part.open("ab") as stream:
                stream.write(line)
            parts[part.name]["count"]+=1
    for name,meta in parts.items():
        meta.update(sha256=m.runtime.sha(STAGE/name),size=(STAGE/name).stat().st_size)
    INDEX.write_text(json.dumps(dict(submitted=False,files=parts),indent=2)+"\n")
    INDEX.with_suffix(".sha256").write_text(m.runtime.sha(INDEX)+"\n")


def verify():
    expected={key(r):r for r in rows()}
    assert len(expected)==460
    assert m.runtime.sha(INDEX)==INDEX.with_suffix(".sha256").read_text().strip()
    index=json.loads(INDEX.read_text())
    assert index["submitted"] is False
    plan=images.plan()
    counts=Counter()
    for name,meta in index["files"].items():
        path=STAGE/name
        assert path.stat().st_size==meta["size"]<=LIMIT and m.runtime.sha(path)==meta["sha256"]
        with path.open("rb") as stream:
            for n,line in enumerate(stream,1):
                item=json.loads(line)
                r=expected.pop(item["custom_id"])
                assert r["arm"]==meta["arm"]
                body=item["body"]
                system,user=body["messages"]
                assert m.dynamic.prompt_hash(system["content"])==r["prompt_sha1"]
                assert body["reasoning_effort"]=="low" and body["max_completion_tokens"]==32768
                if r["model"]=="Carbon":
                    assert body["model"]=="google/gemini-4-carbon" and body["temperature"]==0 and body["seed"]==42
                    assert body["provider"]=={"require_parameters":True}
                else:
                    assert body["model"]=="gpt-6.2-sol" and item["url"]=="/v1/chat/completions"
                    assert item["method"]=="POST" and not {"temperature","seed"}&body.keys()
                if r["mode"]=="Images":
                    assert user["content"][1:]==image_parts(plan["page_images"][r["doc"]])
                else:
                    assert len(user["content"].removeprefix("# SDS Document\n"))==int(r["input_chars"])
                counts[r["arm"]]+=1
            assert meta["count"]==n
    assert not expected
    print(dict(counts),"files",len(index["files"]),"submitted",False)


if __name__=="__main__":
    os.chdir(m.ROOT)
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["stage","verify"])
    action=parser.parse_args().action
    with patch("socket.socket.connect",side_effect=RuntimeError("Offline only")), \
            patch.object(m.workflow,"build_prompt",m.prompt):
        if action=="stage":
            stage()
        verify()
