"""Verify the R4 release manifest, local Markdown links and original evidence inventories."""

import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[2]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_links(files):
    count = 0
    external = set()
    for path in sorted(p for p in files if p.suffix == ".md"):
        for target in re.findall(r"\[[^\]\n]*\]\(([^)\n]+)\)", path.read_text()):
            url = urlsplit(target.strip("<>"))
            if url.scheme or url.netloc:
                external.add(target)
                continue
            linked = (path.parent / unquote(url.path)).resolve() if url.path else path
            if linked not in files and not (
                linked.is_dir() and any(p.is_relative_to(linked) for p in files)
            ):
                raise ValueError(f"{path}: missing release target {target}")
            if url.fragment and linked.suffix == ".md":
                headings = re.findall(r"^#+\s+(.+)$", linked.read_text(), re.M)
                anchors = {
                    re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-")
                    for h in headings
                }
                if unquote(url.fragment) not in anchors:
                    raise ValueError(f"{path}: missing heading {target}")
            count += 1
    print(
        f"{count} local Markdown links resolved, {len(external)} distinct external targets."
    )


def check_evidence(files):
    entries = 0
    archives = 0
    for inventory in sorted(p for p in files if p.name == "sources.json"):
        expected = json.loads(inventory.read_bytes())
        archive = inventory.with_name("evidence.zip")
        if archive in files:
            checksum, filename = archive.with_suffix(".sha256").read_text().split()
            assert (
                filename == archive.name and digest(archive.read_bytes()) == checksum
            ), archive
            with ZipFile(archive) as evidence:
                assert set(evidence.namelist()) == set(expected) | {
                    "sources.json"
                }, archive
                assert json.loads(evidence.read("sources.json")) == expected, archive
                for name, checksum in expected.items():
                    assert digest(evidence.read(name)) == checksum, (archive, name)
            archives += 1
        # The superseded 659-pair inventory belongs to its own archived file versions.
        if inventory.parent.name == "qwen4-results":
            assert archive in files
        else:
            for name, checksum in expected.items():
                if (inventory.parent.name == "qwen4-reasoning-paired-20261216"
                        and name == "paper/r4-25/evidence/projected-em-cases.csv"):
                    # The verified ZIP retains this v7 input. Its live path now contains v8.
                    assert archive in files
                    continue
                target = ROOT / name
                assert (
                    target in files and digest(target.read_bytes()) == checksum
                ), target
        entries += len(expected)
    print(
        f"{entries} source-inventory entries verified in their respective snapshots, {archives} evidence archives."
    )


def main():
    if not __debug__:
        raise RuntimeError("Run without -O so validation checks remain active.")
    paths = (ROOT / "R4_GITHUB_FILES.txt").read_text().splitlines()
    assert paths == sorted(set(paths))
    inventory = ROOT / "R4_GITHUB_SHA256.txt"
    hashes = {}
    for line in inventory.read_text().splitlines():
        checksum, name = line.split("  ", 1)
        assert name not in hashes
        hashes[name] = checksum
    assert set(paths) == set(hashes) | {inventory.name}
    for name, checksum in hashes.items():
        path = (ROOT / name).resolve()
        assert path.is_relative_to(ROOT) and digest(path.read_bytes()) == checksum, name
    files = {ROOT / name for name in paths}
    print(f"{len(hashes)} release SHA-256 digests verified.")
    check_links(files)
    check_evidence(files)


if __name__ == "__main__":
    main()
