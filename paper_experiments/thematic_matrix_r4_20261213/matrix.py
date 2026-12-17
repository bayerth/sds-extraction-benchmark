"""Frozen thematic R4 matrix. The only inference command accepts local Gemma IDs."""
import argparse
from collections import Counter
import csv
import fcntl
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

import yaml
from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from paper_experiments.thematic_gemma_overnight_20261212 import run as previous
from paper_experiments.thematic_r2_r5_scorer_v7_20261212 import runtime as final
from src.experiment_protocol import run_protocol

runtime, runner, workflow = previous.runtime, previous.runner, previous.workflow
dynamic = previous.dynamic
single_prompt = dynamic.build_prompt
BASE = HERE.parent / "thematic_manuscript_r4_20261213"
OUT = ROOT / "real_runs/thematic-matrix-r4-20261213"
LOCAL = {"E4B":"gemma-4-e4b-gguf", "31B":"gemma-4-31b-gguf"}
STRATEGIES = {"ZS":"zero-shot", "SS":"few-shot", "CoT":"zero-shot-cot"}
MODES = {"Text":"pymupdf", "Images":"multimodal"}
LOCAL_CONNECTION = {"local":True, "base_url":"http://localhost:1234/v1"}
ORDER = ["e4b-text-cot","e4b-images-cot","31b-images-zs","31b-images-ss",
         "31b-text-cot","31b-images-cot"]
MANIFEST = HERE / "manifest.json"


def prompt(schema, strategy="zero-shot", examples=None, prompt_dir=None,
           prompt_layout="system-v1", structured_output=False):
    build = single_prompt if strategy == "few-shot" else runtime.build_prompt
    return build(schema, strategy, examples, prompt_dir, prompt_layout, structured_output)


def relative(path):
    return str(Path(path).resolve().relative_to(ROOT))


def write_csv(name, rows):
    with (HERE/name).open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def load(name):
    path = HERE / (name+".yaml")
    return dict(runner.load_config(path), config_file=relative(path))


def check_local(cfg):
    model, = cfg["models"]
    if (model["provider"] != "lmstudio" or model["model"] not in LOCAL.values()
            or cfg["connection"] != LOCAL_CONNECTION or not cfg["run_enabled"]
            or set(model["client_kwargs"]) != {"pdf_mode", "image_dpi"}):
        raise ValueError("Only local LM Studio Gemma requests are allowed")


def config(model, mode, strategy, themes):
    if model in LOCAL:
        template = previous.HERE / "31b-text-single-shot.yaml"
    else:
        template = dynamic.parent.protocol.CONFIGS[model.lower()]
    cfg = yaml.safe_load(template.read_bytes())
    name = f"{model}-{mode}-{strategy}".lower()
    target = HERE / f"{name}.yaml"
    if model in LOCAL:
        cfg["models"][0]["model"] = LOCAL[model]
        cfg["connection"] = LOCAL_CONNECTION.copy()
    else:
        cfg["disabled_reason"] = "Hosted requests are only staged offline, no submission authorized."
    base = OUT/name
    cfg.update(modes=[MODES[mode]], strategies=[STRATEGIES[strategy]],
               sections=[t for t in previous.THEMES if t in themes],
               run_enabled=model in LOCAL, dry_run=model not in LOCAL,
               ground_truth_dir="ground_truth_thematic_r2-r5",
               evaluation_policy=final.scorer.EVALUATION_POLICY,
               protocol_config=relative(target), protocol_manifest=relative(MANIFEST),
               text_cache_dir=relative(OUT/"text-cache"), extraction_dir=relative(base/"raw"),
               output_dir=relative(base/"evaluations"),
               scientific_note="Thematic R4 completion. R2-r2 generation, R2-r5/v7 scoring. One retained response.")
    if strategy == "SS":
        cfg["example_files"] = [dynamic.EXAMPLE_SLOT]
    else:
        cfg.pop("example_files",None)
    target.write_text(yaml.safe_dump(cfg,sort_keys=False))
    return name, load(name)


def extractor(cfg):
    return dynamic.DynamicExtractor(None, cfg["models"][0]["provider"], cfg["modes"][0],
        cfg["strategies"][0], schema_dir=cfg["schema_dir"], prompt_dir=cfg["prompt_dir"],
        example_files=cfg.get("example_files"), ascii_normalize=False, write_text_cache=False,
        text_cache_dir=cfg["text_cache_dir"], prompt_layout="system-v1", structured_output=False)


def prepare():
    if MANIFEST.exists():
        raise FileExistsError("The plan is frozen")
    prior = json.loads((previous.HERE/"manifest.json").read_bytes())
    files = {ROOT/k for k in prior["files"] if not k.startswith("real_runs/")}
    for path in files:
        assert runtime.sha(path)==prior["files"][relative(path)],path
    files.update({Path(__file__).resolve(),BASE/"design.csv",BASE/"cases.csv",
                  previous.HERE/"31b-text/results.json"})
    for sub in ("thematic_r2_r1_20261211","thematic_r2_r2_20261211","thematic_r2_r5_scorer_v7_20261212"):
        files.update((HERE.parent/sub).glob("*.py"))
        files.update((HERE.parent/sub).glob("zero-shot-cot.txt"))
    design=list(csv.DictReader((BASE/"design.csv").open()))
    old={(r["model"],r["mode"],r["strategy"],r["doc"],r["theme"]):r
         for r in csv.DictReader((BASE/"cases.csv").open()) if r["panel"] in ("A","B")}
    assert len(design)==2640 and len(old)==1440
    prompts={}
    for key,r in old.items():
        assert runtime.sha(ROOT/r["source"])==r["sha"]
        assert prompts.setdefault((key[2],key[4]),r["prompt"])==r["prompt"]
    recent=json.loads((previous.HERE/"31b-text/results.json").read_bytes())["evidence"]
    for k,pair in recent.items():
        doc,theme=k.split("/")
        for label,strategy in (("zero_shot","ZS"),("single_shot","SS")):
            ev=pair[label]
            path=ROOT/ev["path"]
            row=json.loads(path.read_bytes())
            assert runtime.sha(path)==ev["sha256"]
            assert (row["doc_id"],row["section"],row["strategy"],row["mode"],row["model"])==(
                doc,theme,STRATEGIES[strategy],"pymupdf",LOCAL["31B"])
            assert row["prompt_sha1"]==prompts[strategy,theme] and not runner.is_api_failure(row)
            assert row["parse_status"]!="failed"
            old["31B","Text",strategy,doc,theme]=dict(source=ev["path"],sha=ev["sha256"])
    assert len(old)==1660
    groups={}
    for r in design:
        key=tuple(r[k] for k in ("model","mode","strategy","doc","theme"))
        if key in old:
            r.update(source=old[key]["source"],status="archived")
        else:
            assert not r["source"]
            groups.setdefault(key[:3],set()).add(key[3:])
            r["status"]="local" if key[0] in LOCAL else "staged"
    requests=[]
    configs=[]
    for (model,mode,strategy),keys in groups.items():
        name,cfg=config(model,mode,strategy,{k[1] for k in keys})
        assert previous.keys(cfg)==keys
        if model in LOCAL:
            check_local(cfg)
            assert name in ORDER
        assert cfg["reasoning"]=="low" and cfg["repetitions"]==1 and not cfg["overwrite"]
        assert cfg["models"][0]["max_output_tokens"]==32768
        files.add(ROOT/cfg["config_file"])
        configs.append(cfg["config_file"])
        ex=extractor(cfg)
        for pdf in runner.documents(cfg):
            files.add(ROOT/pdf)
            for theme in cfg["sections"]:
                req=ex.prepare_section_request(pdf,theme)
                h=dynamic.prompt_hash(req["system_message"])
                assert prompts.setdefault((strategy,theme),h)==h
                assert len(req["example_sources"])==int(strategy=="SS") and not req["task"]
                assert bool(req["input_chars"])==(mode=="Text")
                gt=runner.load_gt(cfg["ground_truth_dir"],pdf.stem,theme)
                assert gt is not None and not workflow.validate(gt,req["schema"])
                files.add(ROOT/cfg["ground_truth_dir"]/pdf.stem.removeprefix("SDS_")/(theme+".json"))
                requests.append(dict(arm=name,model=model,mode=mode,strategy=strategy,doc=pdf.stem,
                    theme=theme,prompt_sha1=h,input_chars=req["input_chars"],pdf_sha256=runtime.sha(pdf),
                    local=model in LOCAL))
    identity=lambda r:tuple(r[k] for k in ("model","mode","strategy","doc","theme"))
    needed={identity(r) for r in design if r["status"]!="archived"}
    assert len(needed)==len(requests)==980 and needed==set(map(identity,requests))
    assert Counter(r["model"] for r in requests)=={"E4B":80,"31B":440,"Carbon":380,"Sol":80}
    assert len(prompts)==33 and len(configs)==14
    write_csv("requests.csv",requests)
    write_csv("coverage.csv",design)
    files.update([HERE/"requests.csv",HERE/"coverage.csv"])
    manifest=dict(configs=configs,packages=runner.environment()["packages"],
                  files={relative(p):runtime.sha(p) for p in sorted(files)})
    MANIFEST.write_text(json.dumps(manifest,indent=2)+"\n")
    MANIFEST.with_suffix(".sha256").write_text(runtime.sha(MANIFEST)+"\n")
    for name in ORDER:
        with run_protocol(load(name)):
            pass
    print(Counter(r["status"] for r in design))


def status():
    for name in ORDER:
        cfg=load(name)
        rows=[json.loads(path.read_bytes()) for path in previous.paths(cfg).values()]
        print(name,len(rows),"/",len(previous.keys(cfg)),"API errors",sum(map(runner.is_api_failure,rows)),
              "parse failures",sum(r["parse_status"]=="failed" for r in rows))


def run_local():
    load_dotenv(ROOT/".env",override=False)
    os.environ["NO_PROXY"]=os.environ["no_proxy"]="localhost,127.0.0.1,::1"
    with (OUT/".local.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for name in ORDER:
            cfg=load(name)
            check_local(cfg)
            marker=OUT/name/"complete.json"
            if marker.exists():
                for path,digest in json.loads(marker.read_text()).items():
                    assert runtime.sha(ROOT/path)==digest
                continue
            print(previous.timestamp(),"Starting",name,flush=True)
            with patch.object(dynamic,"build_prompt",prompt),patch.object(previous,"OUT",OUT):
                previous.run_arm("31b-text" if name.startswith("31b-") else "e4b-images",cfg)
            paths=previous.paths(cfg)
            assert set(paths)==previous.keys(cfg)
            table={(r["doc"],r["theme"]):r for r in csv.DictReader((HERE/"requests.csv").open()) if r["arm"]==name}
            for key,path in paths.items():
                row=json.loads(path.read_bytes())
                assert row["prompt_sha1"]==table[key]["prompt_sha1"]
                assert row["input_chars"]==int(table[key]["input_chars"])
                assert row["model"]==cfg["models"][0]["model"] and row["mode"]==cfg["modes"][0]
                assert row["strategy"]==cfg["strategies"][0] and not runner.is_api_failure(row)
            marker.write_text(json.dumps({relative(p):runtime.sha(p) for p in paths.values()},indent=2)+"\n")
            print(previous.timestamp(),"Completed",name,len(paths),flush=True)


if __name__=="__main__":
    os.chdir(ROOT)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=["prepare","status","run-local"])
    action=parser.parse_args().action
    if action=="status":
        status()
    else:
        runtime.verify()
        with dynamic.parent.protocol.serving("e4b"),patch.object(workflow,"build_prompt",prompt):
            final.install_evaluation()
            if action=="prepare":
                prepare()
            else:
                run_local()
