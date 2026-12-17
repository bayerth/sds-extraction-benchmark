"""Offline R4 Qwen4 paired analysis. Never submit or overwrite model responses."""
from collections import Counter
from datetime import datetime, timedelta
from types import SimpleNamespace
import json
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np
import analyze_carbon as carbon
import qwen4_run as router
import qwen4_local as local
import qwen4_retry_univar as retry

sol, m = carbon.sol, carbon.m
PREVIOUS = m.HERE / "qwen4-results"
REPORT = m.HERE / "qwen4-results-660"
sha = m.runtime.sha


def score(text, doc, theme, source, meta, model):
    # Reconstruct the frozen system and user prompts, then inject the stored answer.
    cfg = m.load(meta["case"].split(".")[0].replace("qwen4-", "carbon-"))
    cfg["models"][0]["provider"] = "lmstudio" if meta["side"] == "local" else "openrouter"
    ex = m.extractor(cfg)
    pdf = Path(cfg["sds_dir"]) / (doc + ".pdf")
    request = ex.prepare_section_request(pdf, theme)
    system, user = source["messages"]
    assert request["system_message"] == system["content"]
    assert request["user_message"] == (user["content"] if isinstance(user["content"],str)
                                        else user["content"][0]["text"])
    reply = (text,meta["prompt_tokens"],meta["completion_tokens"],meta["reasoning_tokens"],meta["seconds"])
    ex.client = SimpleNamespace(model=model, protocol="openai", clear_history=lambda:None,
                                send_pdf_request=lambda *args, **kwargs:reply, runtime_info={})
    with patch.object(m.workflow, "send_text", return_value=reply):
        result = ex.extract_section(pdf, theme)
    assert result.prompt_sha1 == meta["prompt"] and result.raw_response == text
    obj, status = result.data, result.parse_status
    valid = int(not result.schema_errors and status != "failed")
    schema = m.workflow.load_schema(theme, "schemas_thematic_r2-r2")
    gt = m.runner.load_gt("ground_truth_thematic_r2-r5", doc, theme)
    counts = Counter(sol.scorer.evaluate_fields(obj, gt, schema).counts)
    facts = sol.scorer.evaluate_fact_based(obj, gt)
    tp, fp, fn = (facts["fact_based_"+k] for k in ("tp","fp","fn"))
    denominator = 2*tp + fp + fn
    content_den = 2*counts["TP"] + counts["FP"] + counts["FN"] + 2*counts["WV"] + counts["PC"]
    return dict(tp=tp, fp=fp, fn=fn, valid=valid, parse=status,
                fact=200*tp/denominator if denominator else None,
                content=200*counts["TP"]/content_den if content_den else None), obj


def evaluate():
    m.runtime.verify()
    index = router.inventory()
    for doc, digest in index["pdf_sha256"].items():
        assert sha(Path(m.load("carbon-text-ss")["sds_dir"])/(doc+".pdf")) == digest
    assert local.completed(index) == set(index["items"])
    done, billed = router.progress(router.OUT,index["items"])
    assert done == set(index["items"])
    assert not list(router.OUT.glob("*.pending"))
    history = router.rejected(router.OUT,index["items"])
    assert billed + router.reserved(history) <= router.LIMIT
    files, rows, excluded, raw = {}, [], [], []
    ids = set()
    for cid, source in router.staged(index):
        arm, doc, theme = cid.split(".")
        _, mode, method = arm.split("-")
        base = dict(case=cid, mode=mode.title(), strategy={"zs":"ZS","ss":"SS","cot":"CoT"}[method],
                    doc=doc, theme=theme, prompt=m.dynamic.prompt_hash(source["messages"][0]["content"]))
        pair = []
        for label, root in (("local",local.RAW),("router",router.OUT)):
            path = root / (cid+".json")
            files[m.relative(path)] = sha(path)
            record = json.loads(path.read_bytes())
            assert record["custom_id"] == cid and record["index"] == router.INDEX
            if label == "local":
                assert record["refs"] == index["items"][cid] and record["assistant_prefill"] == local.PREFILL
                assert record["runtime"]["instance"]["id"] == local.MODEL
            reply = record["response"]
            assert reply["id"] not in ids
            ids.add(reply["id"])
            choice, = reply["choices"]
            usage = reply["usage"]
            content = choice["message"].get("content") or ""
            reason = usage["completion_tokens_details"]["reasoning_tokens"]
            assert reason == 0
            error = choice.get("error") or {}
            ok = choice["finish_reason"]=="stop" and not error and bool(content.strip())
            end = datetime.fromisoformat(record["started"]) + timedelta(seconds=record["seconds"])
            meta = dict(base,side=label,finish=choice["finish_reason"],complete=ok,
                        code=error.get("code"),message=error.get("message"),started=record["started"],
                        ended=record.get("ended",end.isoformat()),seconds=record["seconds"],
                        prompt_tokens=usage["prompt_tokens"],completion_tokens=usage["completion_tokens"],
                        reasoning_tokens=reason,provider=reply.get("provider","LM Studio"),
                        quantization=record.get("quantization","Q4_K_S"),usd=usage.get("cost"),
                        source=m.relative(path),sha=files[m.relative(path)])
            raw.append(meta)
            if ok:
                scores, obj = score(content, doc, theme, source, meta, reply["model"])
                pair.append((dict(meta,**scores),obj,content))
            else:
                excluded.append(meta)
        if len(pair)==2:
            (a,x,tx),(b,y,ty) = pair
            assert a["tp"]+a["fn"] == b["tp"]+b["fn"]
            for row in (a,b):
                row.update(same_data=int(x is not None and x==y),same_text=int(tx==ty))
                rows.append(row)
    assert len(raw) == len(rows) == 1320 and not excluded
    assert Counter((r["side"],r["mode"],r["strategy"]) for r in rows) == {
        (side,mode,method):110 for side in ("local","router") for mode in sol.MODES for method in sol.METHODS}
    original = retry.RETRY / "original.json"
    old = router.verified(original,retry.ORIGINAL)
    new = json.loads(retry.TARGET.read_bytes())
    assert old["custom_id"] == new["custom_id"] == retry.CASE
    assert old["settings"] == new["settings"] and old["index"] == new["index"]
    assert old["response"]["choices"][0]["error"]["code"] == 502 and router.cost(old) == 0
    assert new["response"]["id"] != old["response"]["id"] and router.provider(new) == "Darkbloom"
    assert sha(retry.TARGET) == sha(retry.RETRY/retry.TARGET.name)
    files[m.relative(original)] = retry.ORIGINAL
    sol.save("receipts.csv", raw)
    sol.save("cases.csv", rows)
    # Verify the original 659 pairs and document the only new pair.
    baseline = carbon.read(PREVIOUS/"cases.csv")
    replayed = carbon.read(REPORT/"cases.csv")
    assert len(baseline) == 1318 and baseline == [r for r in replayed if r["case"] != retry.CASE]
    sol.save("replacement.csv", [r for r in rows if r["case"] == retry.CASE])
    print("Billed",billed,"held",router.reserved(history),"exclusions",len(excluded),flush=True)
    return rows, files


def summarize(rows):
    docs = sorted({r["doc"] for r in rows})
    topics = sorted({r["theme"] for r in rows})
    weights = np.random.default_rng(20261213).multinomial(10,[.1]*10,size=20000)
    tables, contrasts = [], []
    def block(group, name, bootstrap=False, **filters):
        selected = carbon.select(rows,**filters)
        left,right = [carbon.select(selected,side=side) for side in ("local","router")]
        assert [x["case"] for x in left] == [x["case"] for x in right]
        pair = list(zip(left,right))
        values = dict(group=group,name=name,n=len(pair),same_data=sum(r["same_data"] for r in left),
                      same_text=sum(r["same_text"] for r in left))
        for metric in ("fact","content","valid"):
            subset = [(a[metric],b[metric]) for a,b in pair if None not in (a[metric],b[metric])]
            values[metric+"_pairs"]=len(subset)
            for i,side in enumerate(("local","router")):
                values[metric+"_"+side]=np.mean([p[i] for p in subset]) if subset else None
            if subset:
                values[metric+"_delta"]=np.mean([p[0]-p[1] for p in subset])
            if bootstrap:
                c=carbon.paired(right,left,None,name,"Local-OpenRouter",docs,weights,metric)
                assert abs(c["delta"]-values[metric+"_delta"]*(100 if metric=="valid" else 1))<1e-8
                contrasts.append(c)
        for side, data in (("local",left),("router",right)):
            values.update({side+"_"+k:v for k,v in carbon.describe(data).items()})
            values[side+"_median_s"]=median(x["seconds"] for x in data)
            values[side+"_sum_s"]=sum(x["seconds"] for x in data)
        tables.append(values)
    block("all","All",True)
    for mode in sol.MODES:
        block("mode",mode,True,mode=mode)
        for strategy in sol.METHODS:
            block("arm",mode+" "+strategy,True,mode=mode,strategy=strategy)
    for dim,labels in (("doc",docs),("theme",topics)):
        for value in labels:
            block(dim,value,**{dim:value})
    sol.save("summary.csv",tables)
    sol.save("contrasts.csv",contrasts)
    for row in tables:
        print(row["name"],row["n"],row["fact_pairs"],*(round(row[k],3) if row.get(k)!=None else "-" for k in
            ("fact_local","fact_router","fact_delta","local_valid","router_valid","same_data")))


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    REPORT.mkdir(exist_ok=True)
    with patch("socket.socket.connect",side_effect=RuntimeError("Offline only")), patch.object(sol,"REPORT",REPORT), patch.object(m.workflow,"build_prompt",m.prompt):
        rows,files=evaluate()
        summarize(rows)
        for path in [Path(__file__),m.HERE/"qwen4_report.py",Path(retry.__file__),Path(sol.__file__),Path(carbon.__file__),Path(sol.scorer.__file__),
                     Path(m.workflow.__file__),Path(router.__file__),Path(local.__file__),
                     PREVIOUS/"cases.csv",PREVIOUS/"excluded.csv",retry.RETRY/retry.TARGET.name,
                     m.HERE/"qwen4-endpoints.json",router.STAGE/"index.json",local.OUT/"unexpected.json",
                     *REPORT.glob("*.csv"),*Path("ground_truth_thematic_r2-r5").glob("*/*.json"),
                     *Path("schemas_thematic_r2-r2").glob("*.json")]:
            files[m.relative(path)] = sha(path)
        sol.batch.write_json(REPORT/"sources.json",files)
        sol.archive(files)


if __name__=="__main__":
    main()
