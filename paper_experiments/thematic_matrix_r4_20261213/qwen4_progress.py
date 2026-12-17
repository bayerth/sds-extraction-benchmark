"""Read-only local and hosted progress. Never contacts an inference server."""
import argparse
from collections import Counter
from datetime import datetime, timedelta
import fcntl
import json
import sys
import time

import qwen4_local as local
import qwen4_run as hosted
from qwen4_status import response_complete


def active(folder):
    try:
        with (folder / ".lock").open() as stream:
            fcntl.flock(stream, fcntl.LOCK_SH | fcntl.LOCK_NB)
    except BlockingIOError:
        return True
    except FileNotFoundError:
        pass
    return False


def receipts(folder, cases, is_local):
    rows = {}
    errors = []
    for path in folder.glob("*.json"):
        try:
            row = json.loads(path.read_bytes())
            key = path.stem
            hosted.require(key in cases and key == row["custom_id"] and row["index"] == hosted.INDEX,
                           "unknown receipt")
            if is_local:
                hosted.require(row["settings"] == local.SETTINGS and row["assistant_prefill"] == local.PREFILL
                               and row["status"] == 200 and
                               row["runtime"]["quantization"]["name"] == "Q4_K_S", "local settings")
                local.verify_reply(row["response"])
            else:
                hosted.cost(row)
            hosted.require(response_complete(row["response"]), "incomplete generation")
            rows[key] = (path.stat().st_mtime, row.get("attempts", 1), row.get("seconds", 0))
        except FileNotFoundError:
            continue
        except (RuntimeError, ValueError, KeyError, TypeError, ArithmeticError):
            errors.append(path.name)
    return rows, errors


def show():
    cases = hosted.inventory()["items"]
    now = datetime.now().astimezone()
    print(f"Qwen4-35B-A3B   {now:%d.%m.%Y %H:%M:%S}")
    left, bad = receipts(local.RAW, cases, True)
    right, errors = receipts(hosted.OUT, cases, False)
    pairs = left.keys() & right.keys()
    for title, rows, folder in (("LM Studio", left, local.OUT), ("OpenRouter", right, hosted.OUT)):
        label = "fertig" if len(rows) == len(cases) else ("aktiv" if active(folder) else "unvollständig")
        print(f"{title:12} {len(rows):3}/{len(cases)}  {100*len(rows)/len(cases):5.1f} %   {label}")
    print(f"Beide Antworten vorhanden für {len(pairs)} Fälle")
    print(f"\n{'Variante':22} {'Lokal':>7} {'Router':>8} {'Paare':>7}")
    counts = [Counter(cid.split('.')[0] for cid in rows) for rows in (left, right, pairs)]
    for mode, title in (("text","Text"), ("images","Bilder")):
        for kind, label in (("zs","Zero-Shot"),("ss","Single-Shot"),("cot","ZS + CoT")):
            key = f"qwen4-{mode}-{kind}"
            print(f"{title+' '+label:22} {counts[0][key]:3}/110  {counts[1][key]:3}/110 {counts[2][key]:3}/110")
    if local.STATE.exists():
        state = json.loads(local.STATE.read_bytes())
        phase = {"connecting":"Verbindungsaufbau","running":"Anfrage","retry":"Wiederverbindung",
                 "starting":"Start","complete":"Abgeschlossen","stopped":"Angehalten"}.get(state["phase"],state["phase"])
        print(f"\nLetzter lokaler Status um {state['time'][11:19]}   {phase}")
        if state.get("custom_id"):
            print(f"{state['custom_id']}   Versuch {state.get('attempt',1)}")
        if state.get("error"):
            print(f"{state['error']}   Wartezeit {state['delay']} s")
    if left:
        latest = sorted(left.values())
        print(f"Zuletzt gespeichert um {datetime.fromtimestamp(latest[-1][0]):%H:%M:%S}   "
              f"Wiederholungen in gespeicherten Fällen {sum(t[1]-1 for t in latest)}")
        if 12 <= len(latest) < len(cases) and active(local.OUT):
            window = latest[-61:]
            average = (window[-1][0]-window[0][0])/(len(window)-1)
            eta = datetime.fromtimestamp(window[-1][0]) + timedelta(seconds=average*(len(cases)-len(left)))
            print(f"Zuletzt {average:.1f} s/Fall   Geschätztes Ende {eta:%d.%m. %H:%M} Uhr")
    for title, problems in (("Lokal",bad),("OpenRouter",errors)):
        if problems:
            print(f"{title}   {len(problems)} unvollständige oder ungültige Belege, z. B. {problems[0]}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Qwen4-Fortschritt aus lokalen Dateien anzeigen")
    parser.add_argument("--watch", nargs="?", const=30, type=int, metavar="SEKUNDEN",
                        help="regelmäßig aktualisieren, Standard 30 Sekunden")
    args = parser.parse_args()
    if args.watch is not None and args.watch < 1:
        parser.error("Mindestens eine Sekunde angeben")
    try:
        while True:
            if args.watch and sys.stdout.isatty():
                print("\033[2J\033[H", end="")
            show()
            if not args.watch:
                break
            sys.stdout.flush()
            time.sleep(args.watch)
    except KeyboardInterrupt:
        pass
