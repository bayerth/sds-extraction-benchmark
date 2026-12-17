"""Offline by default. Only the explicit start action can submit Carbon requests."""
import argparse
from collections import Counter
import csv
from datetime import datetime
from decimal import Decimal
import fcntl
import hashlib
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / "real_runs/thematic-matrix-r4-20261213"
OUT = BASE / "carbon-openrouter"
STAGE = BASE / "offline"
MODEL = "google/gemini-4-carbon"
URL = "https://openrouter.ai/api/v1/chat/completions"
INDEX_SHA = "7af83dc19c2b94786f375a9ff4e3b9ce895841b2e41cd50a7d58bd428d821ef2"
CASES_SHA = "803838b980db30c7383e1cf16cf2a86efc119a55415566f49520231a66072a7a"
# ECB reference 11 Dec 2026. Round the USD ceiling down to cents.
RATE = Decimal("1.0820")
LIMIT = (Decimal("38") * RATE).quantize(Decimal("0.01"), rounding="ROUND_DOWN")
PRICE = {"prompt": 4, "completion": 20, "request": 0}
# Reserve the full model context at prompt price plus the entire completion cap.
RESERVE = Decimal("5.00")
EXPECTED = {f"carbon-{mode}-{kind}": count for mode in ("text","images")
            for kind,count in (("zs",40),("ss",110),("cot",40))}


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inventory():
    raw = (STAGE/"index.json").read_bytes()
    require(digest(raw)==INDEX_SHA, "Unexpected input index")
    require(digest((HERE/"requests.csv").read_bytes())==CASES_SHA, "Changed matrix")
    with (HERE/"requests.csv").open() as stream:
        cases = {".".join((r["arm"],r["doc"],r["theme"])): r
                 for r in csv.DictReader(stream) if r["model"]=="Carbon"}
    parts = {k:v for k,v in json.loads(raw)["files"].items() if k.startswith("carbon-")}
    require(len(parts)==11 and Counter(r["arm"] for r in cases.values())==EXPECTED,
            "Incomplete Carbon inventory")
    return cases,parts


def staged(cases,parts):
    seen=set()
    for name in sorted(parts,key=lambda n: ("images" in n,n)):
        meta=parts[name]
        data=(STAGE/name).read_bytes()
        require(digest(data)==meta["sha256"],f"Input hash mismatch: {name}")
        lines=data.splitlines()
        require(len(lines)==meta["count"],"Wrong shard length")
        for line in lines:
            item=json.loads(line)
            cid,body=item["custom_id"],item["body"]
            require(cid not in seen and cases[cid]["arm"]==meta["arm"],"Wrong or duplicate case")
            seen.add(cid)
            require(body["model"]==MODEL and body["provider"]=={"require_parameters":True}
                    and body["max_completion_tokens"]==32768 and body["reasoning_effort"]=="low"
                    and body["temperature"]==0 and body["seed"]==42,"Unexpected inference settings")
            system,user=body["messages"]
            require(hashlib.sha1(system["content"].encode()).hexdigest()[:12]==cases[cid]["prompt_sha1"],
                    "Changed prompt")
            if cases[cid]["mode"]=="Images":
                require(isinstance(user["content"],list) and len(user["content"])>1
                        and all(p["image_url"]["url"].startswith("data:image/jpeg;base64,")
                                for p in user["content"][1:]),"Expected inline images")
            else:
                require(isinstance(user["content"],str),"Expected text")
            body["provider"]["max_price"]=PRICE
            yield cid,body
    require(seen==set(cases),"Incomplete coverage")


def atomic(path,data):
    with NamedTemporaryFile("w",dir=path.parent,delete=False) as tmp:
        json.dump(data,tmp,ensure_ascii=False,allow_nan=False)
        tmp.flush()
        os.fsync(tmp.fileno())
    os.replace(tmp.name,path)


def cost(record):
    response=record["response"]
    require(record["status"]==200 and response.get("choices") and not response.get("error")
            and response.get("model")==MODEL,"Inspect unexpected response before continuing")
    value=Decimal(str(response["usage"]["cost"]))
    require(value.is_finite() and 0<=value<=RESERVE,"Unverified charge")
    return value


def progress(folder,cases):
    done=set()
    spent=Decimal(0)
    for path in folder.glob("*.json"):
        record=json.loads(path.read_text())
        cid=record["custom_id"]
        require(cid in cases and cid==path.stem and record["index"]==INDEX_SHA,"Unknown receipt")
        spent+=cost(record)
        done.add(cid)
    pending=[p.stem for p in folder.glob("*.pending") if p.stem not in done]
    require(not pending,f"Unconfirmed request, reconcile before resuming: {pending}")
    return done,spent


def process(folder,cases,items,post):
    done,spent=progress(folder,cases)
    for cid,body in items:
        if cid in done:
            continue
        require(cid in cases and spent+RESERVE<=LIMIT,"Budget stop before next request")
        marker=folder/(cid+".pending")
        started=datetime.now().astimezone().isoformat()
        with marker.open("x") as stream:
            json.dump(dict(start=started,reserved_usd=str(RESERVE),index=INDEX_SHA),stream)
            stream.flush()
            os.fsync(stream.fileno())
        start=time.monotonic()
        result=post(body)
        record=dict(custom_id=cid,index=INDEX_SHA,started=started,seconds=time.monotonic()-start,
                    status=result.status_code,response=result.json(),price_cap=PRICE)
        atomic(folder/(cid+".json"),record)
        spent+=cost(record)
        marker.unlink()
        done.add(cid)
        print(f"{len(done)}/{len(cases)} USD {spent} / {LIMIT} {cid}",flush=True)
    require(done==set(cases),"Incomplete run")


def start(cases,parts):
    from dotenv import dotenv_values
    import requests
    key=os.getenv("OPENROUTER_API_KEY") or dotenv_values(ROOT/".env",interpolate=False).get("OPENROUTER_API_KEY")
    require(key,"Missing OpenRouter API key")
    OUT.mkdir(mode=0o700,exist_ok=True)
    with (OUT/".lock").open("a") as lock, requests.Session() as session:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        session.headers.update(Authorization="Bearer "+key)
        def post(body):
            return session.post(URL,json=body,allow_redirects=False,timeout=(30,1800))
        process(OUT,cases,staged(cases,parts),post)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",nargs="?",choices=["check","status","start"],default="check")
    args=parser.parse_args()
    cases,parts=inventory()
    if args.action!="status":
        counts=Counter(cases[cid]["arm"] for cid,_ in staged(cases,parts))
        require(counts==EXPECTED,"Unexpected case counts")
        print(dict(counts),flush=True)
    done,spent=progress(OUT,cases)
    print(f"Carbon {len(done)}/380 recorded. USD {spent} / {LIMIT}, reserve {RESERVE}.",flush=True)
    if args.action=="start":
        start(cases,parts)


if __name__=="__main__":
    main()
